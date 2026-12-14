// Continuously sample the final Slate swapchain of the game window only.
// No resource is mapped in the frame where its GPU copy was submitted.
// For D3D12 hardware capture, only a fence-checked slot moves to the
// writer thread. For the portable path, issue a deferred CPU readback.
class AsyncGrab
{
    struct Slot
    {
        TUniquePtr<FRHIGPUTextureReadback> Surface;
        TSharedPtr<DeviceSurface> Hardware;
        FFramePayloadPtr Id;
    };
    static constexpr int32 Ring=14;
    Slot Slots[Ring];
    int32 Oldest=0,Filling=0,InUse=0;
    TArray<FFramePayloadPtr> Requests;
    TQueue<TUniquePtr<FCapturedFrameData>,EQueueMode::Spsc> Done;
    FThreadSafeCounter InFlight,Lost;
    FIntPoint Size=FIntPoint::ZeroValue;
    FIntPoint Origin=FIntPoint::ZeroValue;
    FDelegateHandle Handle;
    SWindow* Window=nullptr;
    bool bHeader=true,Accept=true,UseDevice=false;
    void CompleteRT()
    {
        while (InUse>0)
        {
            auto& S=Slots[Oldest];
            if (S.Hardware)
            {
                if (S.Hardware->Fence->NumPendingWriteCommands.GetValue()!=0 || !S.Hardware->Fence->Poll()) break;
                StaticCastSharedPtr<FrameId>(S.Id)->Hardware=S.Hardware;
                Done.Enqueue(MakeUnique<FCapturedFrameData>(Size,MoveTemp(S.Id)));
                Oldest=(Oldest+1)%Ring;--InUse;
                InFlight.Decrement();
                continue;
            }
            if (!S.Surface->IsReady()) break;
            int32 Stride=0,Rows=0;
            void* Buffer=S.Surface->Lock(Stride,&Rows);
            if (Buffer && Stride>=Size.X && Rows>=Size.Y)
            {
                auto Result=MakeUnique<FCapturedFrameData>(Size,MoveTemp(S.Id));
                auto& Pixels=Result->ColorBuffer;
                Pixels.SetNumUninitialized(Size.X*Size.Y);
                if (Size.X==Stride)
                    FMemory::Memcpy(Pixels.GetData(),Buffer,Pixels.Num()*sizeof(FColor));
                else
                    for (int32 Y=0;Y<Size.Y;++Y)
                        FMemory::Memcpy(Pixels.GetData()+Y*Size.X,static_cast<FColor*>(Buffer)+Y*Stride,Size.X*sizeof(FColor));
                Done.Enqueue(MoveTemp(Result));
            }
            else
            {
                if (!Lost.GetValue()) UE_LOG(LogTemp,Error,TEXT("SC invalid readback %d x %d"),Stride,Rows);
                Lost.Increment();
                S.Id.Reset();
            }
            if (Buffer) S.Surface->Unlock();
            Oldest=(Oldest+1)%Ring;--InUse;
            InFlight.Decrement();
        }
    }
    void PresentRT(SWindow& Which,ISlateViewportProvider& View)
    {
        if (&Which!=Window) return;
        CompleteRT();
        if (!Requests.Num()) return;
        auto Id=MoveTemp(Requests[0]);
        Requests.RemoveAt(0,1,EAllowShrinking::No);
        FRHITexture* Input=View.GetBackBufferResource();
        if (!Input || InUse>=Ring)
        {
            Lost.Increment(); InFlight.Decrement();return;
        }
        const FIntPoint Extent(Input->GetSizeX(),Input->GetSizeY());
        const EPixelFormat Format=Input->GetFormat();
        const int32 X=FMath::Clamp(Origin.X,0,FMath::Max(0,Extent.X-Size.X));
        const int32 Y=FMath::Clamp(Origin.Y,0,FMath::Max(0,Extent.Y-Size.Y));
        if (bHeader)
        {
            UE_LOG(LogTemp,Display,TEXT("SC Asynchronous RHI %d x %d, format %d, origin %d,%d, copy %d x %d"),Extent.X,Extent.Y,(int32)Format,X,Y,Size.X,Size.Y);
            bHeader=false;
        }
        if (Size.X>Extent.X || Size.Y>Extent.Y || (Format!=PF_B8G8R8A8 && Format!=PF_A2B10G10R10 && Format!=PF_R8G8B8A8))
        {
            if (!Lost.GetValue()) UE_LOG(LogTemp,Error,TEXT("SC Unsupported presentation framebuffer (%d) extent=%d x %d required=%d x %d"),(int32)Format,Extent.X,Extent.Y,Size.X,Size.Y);
            Lost.Increment();InFlight.Decrement();return;
        }
        StaticCastSharedPtr<FrameId>(Id)->Source=Format;
        Slot& S=Slots[Filling];
        if (UseDevice)
        {
            if ((Format!=PF_A2B10G10R10 && Format!=PF_B8G8R8A8) || (S.Hardware && !S.Hardware.IsUnique()))
            {
                if (!Lost.GetValue()) UE_LOG(LogTemp,Error,TEXT("SC LiveDX busy slot %d or incompatible format %d"),Filling,int32(Format));
                Lost.Increment();InFlight.Decrement();return;
            }
            auto& RHICmd=FRHICommandListImmediate::Get();
            if (!S.Hardware)
            {
                S.Hardware=MakeShared<DeviceSurface>();
                auto& H=*S.Hardware;
                const auto D=FRHITextureCreateDesc::Create2D(TEXT("SCFinalSurface"),Size,Format)
                    .SetFlags(ETextureCreateFlags::ShaderResource|ETextureCreateFlags::RenderTargetable|ETextureCreateFlags::Shared)
                    .SetInitialState(ERHIAccess::CopyDest);
                H.Texture=RHICmd.CreateTexture(D);
                H.Fence=RHICreateGPUFence(TEXT("SCWindowReady"));
                H.Device=GDynamicRHI->RHIGetNativeDevice();
                H.Resource=H.Texture->GetNativeResource();
            }
            else RHICmd.Transition(FRHITransitionInfo(S.Hardware->Texture,ERHIAccess::Present,ERHIAccess::CopyDest));
            S.Id=MoveTemp(Id);
            FRHICopyTextureInfo Info;
            Info.SourcePosition=FIntVector(X,Y,0);Info.Size=FIntVector(Size.X,Size.Y,1);
            RHICmd.Transition(FRHITransitionInfo(Input,ERHIAccess::Unknown,ERHIAccess::CopySrc));
            RHICmd.CopyTexture(Input,S.Hardware->Texture,Info);
            RHICmd.Transition(FRHITransitionInfo(Input,ERHIAccess::CopySrc,ERHIAccess::Present));
            RHICmd.Transition(FRHITransitionInfo(S.Hardware->Texture,ERHIAccess::CopyDest,ERHIAccess::Present));
            S.Hardware->Fence->Clear();
            RHICmd.WriteGPUFence(S.Hardware->Fence);
            ++InUse;Filling=(Filling+1)%Ring;return;
        }
        if (!S.Surface) S.Surface=MakeUnique<FRHIGPUTextureReadback>(TEXT("ShanChengRealTime"));
        S.Id=MoveTemp(Id);
        FRHICommandListImmediate& Cmd=FRHICommandListImmediate::Get();
        Cmd.Transition(FRHITransitionInfo(Input,ERHIAccess::Unknown,ERHIAccess::CopySrc));
        S.Surface->EnqueueCopy(Cmd,Input,FIntVector(X,Y,0),0,FIntVector(Size.X,Size.Y,1));
        Cmd.Transition(FRHITransitionInfo(Input,ERHIAccess::CopySrc,ERHIAccess::Present));
        ++InUse; Filling=(Filling+1)%Ring;
    }
public:
    AsyncGrab(TSharedRef<SViewport> Widget,FIntPoint WH,bool CpuOnly=false)
    {
        Size=WH;
        UseDevice=!CpuOnly && FParse::Param(FCommandLine::Get(),TEXT("SCGPU")) && FParse::Param(FCommandLine::Get(),TEXT("SCNvEnc"));
        auto Owner=FSlateApplication::Get().FindWidgetWindow(Widget);
        Window=Owner.Get();
        if (!Window) return;
        FArrangedChildren Children(EVisibility::Visible);
        Children.AddWidget(FArrangedWidget(Owner.ToSharedRef(),Owner->GetWindowGeometryInWindow()));
        FWidgetPath Path(Owner.ToSharedRef(),Children);
        if (Path.ExtendPathTo(FWidgetMatcher(Widget),EVisibility::Visible))
        {
            const auto Child=Path.FindArrangedWidget(Widget).Get(FArrangedWidget::GetNullWidget());
            const auto XY=Child.Geometry.GetAbsolutePosition();
            Origin=FIntPoint(FMath::RoundToInt(XY.X),FMath::RoundToInt(XY.Y));
        }
    }
    bool StartCapturingFrames()
    {
        if (!Window) return false;
        auto R=FSlateApplication::Get().GetRenderer();
        Handle=R->OnBackBufferReadyToPresent().AddRaw(this,&AsyncGrab::PresentRT);
        return Handle.IsValid();
    }
    void CaptureThisFrame(FFramePayloadPtr Ticket)
    {
        if (!Accept) return;
        InFlight.Increment();
        ENQUEUE_RENDER_COMMAND(ShanChengTagFrame)([this,Key=MoveTemp(Ticket)](FRHICommandListImmediate&)
        {
            Requests.Add(Key);
        });
    }
    TArray<FCapturedFrameData> GetCapturedFrames()
    {
        TArray<FCapturedFrameData> Results;
        TUniquePtr<FCapturedFrameData> One;
        while (Done.Dequeue(One)) Results.Add(MoveTemp(*One));
        return Results;
    }
    void StopCapturingFrames() { Accept=false; }
    bool HasOutstandingFrames() const { return InFlight.GetValue()>0; }
    void Shutdown()
    {
        if (!Handle.IsValid()) return;
        if (FSlateApplication::IsInitialized()) FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().Remove(Handle);
        Handle.Reset();
        ENQUEUE_RENDER_COMMAND(ShanChengCloseFrame)([this](FRHICommandListImmediate& Cmd)
        {
            if (InUse>0) { Cmd.SubmitAndBlockUntilGPUIdle(); CompleteRT(); }
            for (auto& S:Slots) {S.Surface.Reset();S.Hardware.Reset();}
        });
        FlushRenderingCommands();
        UE_LOG(LogTemp,Display,TEXT("SC Async capture lost %d pending %d"),Lost.GetValue(),InFlight.GetValue());
    }
    ~AsyncGrab(){Shutdown();}
};

