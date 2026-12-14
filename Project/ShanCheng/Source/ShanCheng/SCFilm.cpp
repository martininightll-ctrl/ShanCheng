#include "SCRiver.h"
#include "SCLiveDX.h"
#include "Async/Async.h"
#include "ImageUtils.h"
#include "AudioDevice.h"
#include "ISubmixBufferListener.h"
#include "Engine/GameViewportClient.h"
#include "InputKeyEventArgs.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/PostProcessVolume.h"
#include "FrameGrabber.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Layout/WidgetPath.h"
#include "Layout/ArrangedChildren.h"
#include "Widgets/SWindow.h"
#include "Slate/SlateViewportProvider.h"
#include "RenderingThread.h"
#include "RHIGPUReadback.h"
#include "RHICommandList.h"
#include "Slate/SceneViewport.h"
#include "Widgets/SViewport.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "HAL/PlatformFileManager.h"
#include "HAL/PlatformProcess.h"
#include "HAL/FileManager.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "HAL/PlatformTime.h"
#include "HAL/ThreadSafeBool.h"
#include "Containers/Queue.h"
#include "Misc/ScopeLock.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

using namespace SCX;
namespace SCFilm
{
// The writer holds a shared lease on each slot until its bitstream is complete.
struct DeviceSurface
{
    FTextureRHIRef Texture;
    FGPUFenceRHIRef Fence;
    void* Device=nullptr;
    void* Resource=nullptr;
};
struct FrameId final : IFramePayload
{
    TSharedPtr<DeviceSurface> Hardware;
    double Stamp;
    int32 Index;
    EPixelFormat Source=PF_B8G8R8A8;
    FrameId(double T,int32 I):Stamp(T),Index(I){}
};
#include "SCReadback.inl"
class LiveMix final : public ISubmixBufferListener
{
public:
    FCriticalSection Lock;
    TArray<float> Samples;
    bool bActive=false;
    int32 Rate=0,Channels=0;
    double Start=0.;
    virtual bool IsRenderingAudio() const override {return true;}
    virtual void OnNewSubmixBuffer(const USoundSubmix*,float* In,int32 Length,int32 Count,const int32 Hz,double) override
    {
        FScopeLock Guard(&Lock);
        if (!bActive || Length<=0 || Samples.Num()>72000000) return;
        if (Rate==0) {Rate=Hz;Channels=Count;Start=FPlatformTime::Seconds();}
        if (Rate==Hz && Count==Channels) Samples.Append(In,Length);
    }
};
class LiveWriter final : public FRunnable
{
public:
    TUniquePtr<IFileHandle> Output;
    FString Prefix,EncoderPath,Diagnostics;
    bool EncodeLive=false;
    TUniquePtr<FSCLiveDX> Hardware;
    TArray<FTextureRHIRef> Pinned;
    FProcHandle Encoder;
    void* InPipe=nullptr;
    void* ErrPipe=nullptr;
    int32 Peak=0;
    double MaxWrite=0.,TotalWrite=0.;
    bool StartCodec(const FCapturedFrameData& Frame,EPixelFormat Format)
    {
        void* ReadHandle=nullptr;
        void* OutputHandle=nullptr;
        if (!FPlatformProcess::CreatePipe(ReadHandle,InPipe,true)) return false;
        if (!FPlatformProcess::CreatePipe(ErrPipe,OutputHandle,false))
        {
            FPlatformProcess::ClosePipe(ReadHandle,InPipe);InPipe=nullptr;
            return false;
        }
        const TCHAR* Pixels=Format==PF_A2B10G10R10?TEXT("x2bgr10le"):Format==PF_R8G8B8A8?TEXT("rgba"):TEXT("bgra");
        const bool Direct=Format==PF_A2B10G10R10 && FParse::Param(FCommandLine::Get(),TEXT("SCNativeRGB"));
        // x2bgr10le directly into NVENC. Hardware matrix measured with
        // RGB primaries, secondary colours, white and black on this adapter.
        const TCHAR* Filter=Direct?TEXT("-pix_fmt x2bgr10le -colorspace smpte170m"):
            TEXT("-vf scale=in_range=full:out_range=limited:out_color_matrix=bt709:flags=fast_bilinear,format=p010le -colorspace bt709");
        const FString Args=FString::Printf(
            TEXT("-y -nostdin -hide_banner -loglevel error -filter_threads 3 -f rawvideo -pix_fmt %s -video_size %dx%d -framerate 30 -i pipe:0 ")
            TEXT("-an %s -color_primaries bt709 -color_trc bt709 -color_range tv -c:v hevc_nvenc -preset p2 -tune ll -g 1 -bf 0 -profile:v main10 -rc constqp -qp 9 -b:v 0 -tag:v hvc1 \"%s_capture.mp4\""),
            Pixels,Frame.BufferSize.X,Frame.BufferSize.Y,Filter,*Prefix);
        UE_LOG(LogTemp,Display,TEXT("SC Native RGB encoding=%d"),Direct);
        uint32 ProcessId=0;
        Encoder=FPlatformProcess::CreateProc(*EncoderPath,*Args,false,true,true,&ProcessId,0,nullptr,OutputHandle,ReadHandle,OutputHandle);
        FPlatformProcess::ClosePipe(ReadHandle,OutputHandle);
        return Encoder.IsValid();
    }
    bool StoreFrame(const FCapturedFrameData& Frame,int32 Length,EPixelFormat Format)
    {
        const uint8* Bytes=reinterpret_cast<const uint8*>(Frame.ColorBuffer.GetData());
        if (!EncodeLive) return Output && Output->Write(Bytes,Length);
        if (bError && !Encoder.IsValid()) return false;
        if (!Encoder.IsValid() && !StartCodec(Frame,Format)) return false;
        Diagnostics+=FPlatformProcess::ReadPipe(ErrPipe);
        int32 DoneBytes=0;
        while (DoneBytes<Length)
        {
            int32 N=0;
            if (!FPlatformProcess::WritePipe(InPipe,Bytes+DoneBytes,Length-DoneBytes,&N) || N<=0) return false;
            DoneBytes+=N;
        }
        return true;
    }
    TQueue<TUniquePtr<FCapturedFrameData>,EQueueMode::Spsc> Ready;
    TUniquePtr<FRunnableThread> Worker;
    FThreadSafeCounter Pending;
    FThreadSafeBool bClosing=false;
    FThreadSafeBool bError=false;
    FString Index=TEXT("ordinal,source,seconds,width,height,bytes,pixfmt\n");
    int32 Count=0;
    FEvent* Wake=nullptr;
    bool InitFile(const FString& Path)
    {
        EncodeLive=FParse::Param(FCommandLine::Get(),TEXT("SCNvEnc"));
        Prefix=Path.LeftChop(4);
        if (EncodeLive)
        {
            EncoderPath=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("../../Tools/ffmpeg.exe"));
            FPaths::CollapseRelativeDirectories(EncoderPath);
            if (!FPaths::FileExists(EncoderPath)) EncoderPath=TEXT("D:/ShanCheng/Tools/ffmpeg.exe");
            if (!FPaths::FileExists(EncoderPath)) return false;
            if (FParse::Param(FCommandLine::Get(),TEXT("SCGPU")))
            {
                Hardware=MakeUnique<FSCLiveDX>();
                if (!Hardware->Start(Prefix,EncoderPath)) return false;
            }
        }
        else
        {
            Output.Reset(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*Path,false,true));
            if (!Output) return false;
        }
        Wake=FPlatformProcess::GetSynchEventFromPool(false);
        Worker.Reset(FRunnableThread::Create(this,TEXT("ShanChengFrameArchive"),0,TPri_Normal));
        return Worker.IsValid();
    }
    void Push(FCapturedFrameData&& Data)
    {
        if (Pending.GetValue()>62) {bError=true;return;}
        Peak=FMath::Max(Peak,Pending.Increment()); Ready.Enqueue(MakeUnique<FCapturedFrameData>(MoveTemp(Data))); Wake->Trigger();
    }
    virtual uint32 Run() override
    {
        for (;;)
        {
            TUniquePtr<FCapturedFrameData> Item;
            while (Ready.Dequeue(Item))
            {
                auto& Frame=*Item;
                const auto Marker=StaticCastSharedPtr<FrameId>(Frame.Payload);
                // Preserve native 10:10:10:2. Conversion is an encoding step after recording.
                int32 Bytes=Frame.ColorBuffer.Num()*sizeof(FColor);
                const double Begin=FPlatformTime::Seconds();
                bool Success=false;
                if (Marker && Marker->Hardware && Hardware)
                {
                    auto& H=*Marker->Hardware;
                    Pinned.AddUnique(H.Texture);
                    Bytes=Frame.BufferSize.X*Frame.BufferSize.Y*4;
                    Success=!bError && Hardware->Submit(H.Device,H.Resource,Frame.BufferSize,Count);
                    if (!Success && !bError) UE_LOG(LogTemp,Error,TEXT("SC LiveDX rejected frame %d"),Count);
                    Marker->Hardware.Reset();
                }
                else if (Bytes>0 && Marker && !Hardware)
                    Success=StoreFrame(Frame,Bytes,Marker->Source);
                if (Success)
                {
                    Index+=FString::Printf(TEXT("%d,%d,%.7f,%d,%d,%d,%s\n"),Count++,Marker->Index,Marker->Stamp,
                        Frame.BufferSize.X,Frame.BufferSize.Y,Bytes,Marker->Source==PF_A2B10G10R10 ? TEXT("x2bgr10le") :
                        Marker->Source==PF_R8G8B8A8 ? TEXT("rgba") : TEXT("bgra"));
                }
                else bError=true;
                const double Spent=FPlatformTime::Seconds()-Begin;
                TotalWrite+=Spent;MaxWrite=FMath::Max(MaxWrite,Spent);
                Pending.Decrement();
            }
            if (bClosing && Pending.GetValue()==0) return 0;
            Wake->Wait(450);
        }
    }
    void Close()
    {
        bClosing=true;
        if (Worker)
        {
            Wake->Trigger();
            Worker->WaitForCompletion();Worker.Reset();
            if (Hardware)
            {
                if (!Hardware->Finish()) bError=true;
                Hardware.Reset();
                Pinned.Reset();
            }
            UE_LOG(LogTemp,Display,TEXT("SC archive peak=%d average=%.2f ms worst=%.2f ms NVEnc=%d"),Peak,TotalWrite*1e3/FMath::Max(1,Count),MaxWrite*1e3,(int32)EncodeLive);
            if (InPipe)
            {
                FPlatformProcess::ClosePipe(nullptr,InPipe);InPipe=nullptr;
            }
            if (Encoder.IsValid())
            {
                FPlatformProcess::WaitForProc(Encoder);
                int32 Result=-1;
                if (!FPlatformProcess::GetProcReturnCode(Encoder,&Result) || Result!=0) bError=true;
                UE_LOG(LogTemp,Display,TEXT("SC hardware encoder exit=%d"),Result);
                FPlatformProcess::CloseProc(Encoder);
            }
            if (ErrPipe)
            {
                Diagnostics+=FPlatformProcess::ReadPipe(ErrPipe);
                FPlatformProcess::ClosePipe(ErrPipe,nullptr);ErrPipe=nullptr;
                if (Diagnostics.Len()) UE_LOG(LogTemp,Warning,TEXT("SC video encoder: %s"),*Diagnostics);
            }
        }
        if (Wake) {FPlatformProcess::ReturnSynchEventToPool(Wake);Wake=nullptr;}
        Output.Reset();
    }
    virtual ~LiveWriter() override {Close();}
};
static View Look(FVector P,FVector Aim,float HFov,float Roll=0.f,float FStop=5.4f)
{
    FRotator R=(Aim-P).Rotation();R.Roll=Roll;
    return {P,R,HFov,(float)FVector::Dist(P,Aim),FStop,false};
}
static View Reference(Obj J)
{
    return Look(Pos(J,TEXT("loc")),Pos(J,TEXT("aim")),Number(J,TEXT("hfov"),63.),Number(J,TEXT("roll")),6.3f);
}
static FString RowVector(FVector V){return FString::Printf(TEXT("%.1f,%.1f,%.1f"),V.X,V.Y,V.Z);}
}
// A single deferred, UI-free copy from the actual game viewport. The game
// thread only queues the request and polls. PNG compression and disk IO
// do not delay the frame presenting the shutter release.
class FSCRiverPhoto
{
public:
    TUniquePtr<SCFilm::AsyncGrab> Grab;
    TFuture<bool> Job;
    FIntPoint Extent=FIntPoint::ZeroValue;
    double Begin=0.;
    bool Armed=false;
    FString Output;
    bool Capture(FSCRiver& G,const FString& File)
    {
        if (Armed || Job.IsValid()) return false;
        auto* V=G.W->GetGameViewport();
        if (!V || !V->GetGameViewport()) return false;
        const auto Widget=V->GetGameViewportWidget();
        if (!Widget || StaticCastSharedPtr<FSceneViewport>(Widget->GetViewportInterface().Pin()).Get()!=V->GetGameViewport()) return false;
        auto Size=V->GetGameViewport()->GetSizeXY();
        if (Size.X<160 || Size.Y<90 || int64(Size.X)*Size.Y>33554432) return false;
        if (!Grab || Size!=Extent)
        {
            Grab=MakeUnique<SCFilm::AsyncGrab>(Widget.ToSharedRef(),Size,true);
            if (!Grab->StartCapturingFrames()) {Grab.Reset();return false;}
            Extent=Size;
        }
        Output=File;Begin=FPlatformTime::Seconds();
        Grab->CaptureThisFrame(MakeShared<SCFilm::FrameId,ESPMode::ThreadSafe>(Begin,0));
        Armed=true;
        return true;
    }
    bool Busy()
    {
        if (Armed)
        {
            auto Ready=Grab->GetCapturedFrames();
            if (Ready.IsEmpty())
            {
                if (FPlatformTime::Seconds()-Begin<2.4) return true;
                Armed=false;Grab.Reset();
                UE_LOG(LogTemp,Warning,TEXT("SC photo readback timeout"));
                return false;
            }
            Armed=false;
            auto& A=Ready[0];
            auto Marker=StaticCastSharedPtr<SCFilm::FrameId>(A.Payload);
            if (!Marker || A.ColorBuffer.Num()!=Extent.X*Extent.Y) return false;
            Job=Async(EAsyncExecution::ThreadPool,[Raw=MoveTemp(A.ColorBuffer),Dim=Extent,Format=Marker->Source,Path=Output]() mutable
            {
                for (auto& C:Raw)
                {
                    if (Format==PF_A2B10G10R10)
                    {
                        uint32 P; FMemory::Memcpy(&P,&C,4);
                        const auto Ch=[](uint32 A){return uint8(((A&1023u)*255u+511u)/1023u);};
                        C=FColor(Ch(P),Ch(P>>10),Ch(P>>20),255);
                    }
                    else
                    {
                        if (Format==PF_R8G8B8A8) Swap(C.R,C.B);
                        C.A=255;
                    }
                }
                TArray64<uint8> Png;
                FImageUtils::PNGCompressImageArray(Dim.X,Dim.Y,TArrayView64<const FColor>(Raw.GetData(),Raw.Num()),Png);
                const FString Temp=Path+TEXT(".writing");
                return Png.Num()>4096 && FFileHelper::SaveArrayToFile(Png,*Temp) && IFileManager::Get().Move(*Path,*Temp,true);
            });
            return true;
        }
        if (!Job.IsValid()) return false;
        if (!Job.IsReady()) return true;
        const bool OK=Job.Get();Job=TFuture<bool>();
        UE_LOG(LogTemp,Display,TEXT("SC photo asynchronous %dx%d done=%d delay=%.3f"),Extent.X,Extent.Y,int32(OK),FPlatformTime::Seconds()-Begin);
        return false;
    }
};
bool FSCRiver::RequestAlbum()
{
    if (!Album) Album=MakeShared<FSCRiverPhoto>();
    return Album->Capture(*this,PhotoPath);
}
bool FSCRiver::AlbumPending()
{
    return Album && Album->Busy();
}
class FSCRiverFilm
{
public:
    bool EveryFrame=false,Review=false,Validate=false,Record=false,Rehearsal=false,Running=false,Done=false,Ending=false;
    bool WheelFault=false,bVista=false;
    struct Marker
    {
        FVector At;
        int32 Mode;
        float Reach;
    };
    TArray<Marker> Markers;
    FString WalkReport=TEXT("frame,seconds,point,run,x,y,z,v,vz,yaw,slope,foot_lx,foot_ly,foot_lz,foot_rx,foot_ry,foot_rz,ball_lx,ball_ly,ball_lz,ball_rx,ball_ry,ball_rz,fallback,falling\n");
    double LastGain=-1.;
    FVector LaunchPoint=FVector::ZeroVector;
    double Highest=0.,Activation=-1.;
    bool bTriedAbort=false,bSawFlight=false,bJetLock=false;
    int32 FlightMarker=-1;
    int32 LastDiagnostic=-1;
    int32 BypassMark=-1;
    double BypassUntil=0.,BypassSign=0.;
    int32 CallMark=-1;
    double CallStart=0.,Interacted=-1.;
    float BestDistance=1.e10f;
    void LoadMarkers(FSCRiver& G,const FString& Plan)
    {
        FString FolderName=TEXT("D:/ShanCheng/Logs/routes/");
        TArray<FString> Rows;
        if (FFileHelper::LoadFileToStringArray(Rows,*(FolderName+FPaths::MakeValidFileName(Plan)+TEXT(".csv"))))
        {
            for (auto& Line:Rows)
            {
                TArray<FString> Cells;
                if (Line.ParseIntoArray(Cells,TEXT(","),true)!=5 || !Cells[0].IsNumeric()) continue;
                Marker T;
                T.At=FVector(FCString::Atod(*Cells[0]),FCString::Atod(*Cells[1]),FCString::Atod(*Cells[2]))*100.;
                T.Mode=FCString::Atoi(*Cells[3]);T.Reach=FMath::Clamp(FCString::Atof(*Cells[4]),6.f,240.f);
                Markers.Add(T);
            }
        }
        if (Markers.Num()<2) {Check(false,TEXT("Missing or invalid walk test"));Exit(G);return;}
        G.Yaw=(Markers[1].At-Markers[0].At).Rotation().Yaw;G.Pitch=-14.f;G.bCut=true;
        G.Hero->PlaceFeet(Markers[0].At,G.Yaw);
        UE_LOG(LogTemp,Display,TEXT("SC Route %s %d survey marks starting %s"),*Plan,Markers.Num(),*Markers[0].At.ToString());
        Index=1;
    }
    void Traverse(FSCRiver& G,float Dt)
    {
        auto* H=G.Hero;
        const FVector P=G.PlayerFeet();
        auto* Mesh=H->GetMesh();
        auto Foot=[&](const TCHAR* Joint){return SCFilm::RowVector(Mesh->GetSocketLocation(FName(Joint)));};
        if (!Markers.IsValidIndex(Index)) return;
        const Marker T=Markers[Index];
        Segment=Index;
        WalkReport+=FString::Printf(TEXT("%d,%.6f,%d,%d,%s,%.3f,%.3f,%.2f,%.3f,%s,%s,%s,%s,%.2f,%d\n"),
            FrameCount,Elapsed,Index,T.Mode,*SCFilm::RowVector(P),H->GetVelocity().Size2D(),H->GetVelocity().Z,H->GetActorRotation().Yaw,
            H->StepGrade,*Foot(TEXT("foot_l")),*Foot(TEXT("foot_r")),*Foot(TEXT("ball_l")),*Foot(TEXT("ball_r")),
            FVector::Dist(G.Frame.P,H->GetActorLocation()),int32(H->bFallingNow));
        const FVector Delta=T.At-P;
        const float D=(float)Delta.Size2D();
        if (T.Mode<=-49 && T.Mode>=-56)
        {
            if (FlightMarker!=Index)
            {
                FlightMarker=Index;Activation=Elapsed;LaunchPoint=P;Highest=0.;
                bTriedAbort=bSawFlight=bJetLock=false;
            }
            const double Tm=Elapsed-Activation;
            auto FinishStep=[&](bool OK,const TCHAR* TaskName)
            {
                Check(OK,FString::Printf(TEXT("Remote %s mark=%d peak=%.3fm distance=%.3fm held=%.2f control=%d at %s t=%.3f"),TaskName,Index,Highest*.01,
                    FVector::Dist2D(P,LaunchPoint)*.01,Tm,(int)G.bRobot,*P.ToString(),Elapsed));
                if (!OK) { Index=Markers.Num();Duration=Elapsed+1.53;return; }
                ++Index;LastGain=-1.;BestDistance=1.e10f;
                if (Index==Markers.Num()) Duration=Elapsed+1.57;
            };
            if (Tm>16. || Elapsed>Duration-.29) {FinishStep(false,TEXT("timeout"));return;}
            if (T.Mode==-52)
            {
                if (Tm>T.Reach*.04)FinishStep(true,TEXT("wait"));
                return;
            }
            if (T.Mode==-53 || T.Mode==-54)
            {
                const bool Out=T.Mode==-53;
                if (!bTriedAbort && Tm>.635 && G.Nearby.Type==SCX::Option::Lift && G.Nearby.Id==(Out?6:5))
                {G.Pad.Talk=true;bTriedAbort=true;}
                if (bTriedAbort && Tm>2.58 && G.LiftTime<0.f)
                    FinishStep(G.AtHome()!=Out && FVector::Distance(G.PlayerFeet(),Pos(ChildAt(G.Play,TEXT("lifts"),Out?5:6)))<135.,
                        Out?TEXT("out of flat"):TEXT("back to flat"));
                return;
            }
            if (T.Mode==-55)
            {
                if (!bTriedAbort && Tm>.38) {G.Pad.Jump=G.Pad.Hold=true;bTriedAbort=true;}
                if (Tm>1.5) FinishStep(G.bRobot && !G.bJetFall && G.JetTimer<=0.f && G.JetRest<=0.f && Highest<5. && G.InStudio(),TEXT("interior interlock"));
                Highest=FMath::Max(Highest,P.Z-LaunchPoint.Z);
                return;
            }
            if (T.Mode==-56)
            {
                if (!bTriedAbort && Tm>.71) {G.Pad.Home=true;bTriedAbort=true;}
                if (Tm>2.65) FinishStep(!G.bRobot && G.AtHome(),TEXT("Home key"));
                return;
            }
            if (Tm<.389) return;
            if (!bTriedAbort)
            {
                G.Pad.Jump=true;G.Pad.Hold=true;bTriedAbort=true;
                return;
            }
            Highest=FMath::Max(Highest,P.Z-LaunchPoint.Z);
            if (G.JetTimer>0.f && H->bFallingNow) bSawFlight=true;
            if (T.Mode==-51)
            {
                if (Tm>1.116) FinishStep(G.JetRest>0.f && !bSawFlight && Highest<5.,TEXT("cooldown"));
                return;
            }
            G.Pad.Hold=Tm<(T.Mode==-49?4.57:1.078);
            if (G.JetTimer>0.f && Tm<3.561)
            {
                G.Pad.Forward=Tm<.805?.22f:.793f;
                if (T.Mode==-50) G.Pad.Right=.38f;
                if (!bJetLock && Tm>1.64 && T.Mode==-49 && T.Reach<42.f)
                {G.Pad.Robot=true;bJetLock=true;}
            }
            if (Tm>1.19 && G.JetTimer<=0.f && !G.bJetFall && !H->bFallingNow)
            {
                const bool Held=T.Mode==-49;
                const bool Fly=G.bRobot && G.Relay==G.Hero && bSawFlight && G.Pilot && G.Pilot!=G.Hero &&
                    FVector::Distance(G.Pilot->Feet(),G.LastPilot)<3. && FVector::Dist2D(P,LaunchPoint)>(Held?750.:83.) &&
                    (Held?Tm>4.38:true) && Highest>(Held?420.:90.) && Highest<(Held?510.:356.) && G.JetRest>2.8f;
                FinishStep(Fly,Held?TEXT("takeoff, steering, height, lock, timed landing"):TEXT("release landing"));
            }
            return;
        }
        if (T.Mode<=-20 && T.Mode>=-48)
        {
            // Full trip tests. Every action below goes through the same input
            // frame as the keyboard, including the shop conversation and lifts.
            // No mission flags, destinations or player transforms are written.
            const int32 Act=-T.Mode;
            if (CallMark!=Index) {CallMark=Index;CallStart=Elapsed;Interacted=-1.;}
            auto Complete=[&](bool OK)
            {
                Check(OK,FString::Printf(TEXT("Vanso walk mark=%d act=%d jobs=%d,%d,%d focus=%d option=%d nearby=%d form=%d panel=%d location=%s t=%.3f"),
                    Index,Act,G.Done[5],G.Done[6],G.Done[7],G.Focus,int32(G.Nearby.Type),G.Nearby.Id,H->Style,int32(G.Panel),*P.ToString(),Elapsed));
                if (!OK) {Index=Markers.Num();Duration=Elapsed+1.13;return;}
                ++Index;LastGain=-1.;BestDistance=1.e10f;
                if (Index==Markers.Num()) Duration=Elapsed+2.45;
            };
            if (Elapsed-CallStart>38. || Elapsed>Duration-.23) {Complete(false);return;}
            const bool Lift=Act==22 || Act==23 || Act==27 || Act==28 || Act==37 || Act==46;
            const int32 FloorTarget=Act==22?3:Act==23?0:(Act==27 || Act==46)?2:Act==37?1:4;
            const bool BKey=Act==30 || Act==31;
            const bool Desk=Act==20 || Act==29 || Act==32 || Act==36 || Act==38 || Act==39 || Act==41;
            const int32 Speaker=(Act==32 || Act==36)?5:(Act==38 || Act==41)?6:Act==39?3:7;
            const int32 Station=Act==22?4:Act==23 || Act==37?2:Act==27?0:Act==46?1:3;
            const int32 JobId=((Act>=32 && Act<=36) || Act==45)?5:Act>=38?6:7;
            if (Interacted<0.)
            {
                const float Turn=BKey?0.f:FMath::FindDeltaAngleDegrees(G.Yaw,(float)Delta.Rotation().Yaw);
                G.Pad.MX=FMath::Clamp(Turn,-Dt*132.f,Dt*132.f)/.165f;
                if (Elapsed-CallStart>(Lift?.362:.693) && (FMath::Abs(Turn)<6.5 || D<11.f) && H->GetVelocity().Size2D()<17.)
                {
                    const auto Need=Lift?SCX::Option::Lift:Desk?SCX::Option::Person:SCX::Option::Use;
                    const int32 Want=Lift?Station:Desk?Speaker:JobId;
                    if (BKey) {G.Pad.Robot=true;Interacted=Elapsed;}
                    else if (Act==42 || Act==43) {G.Pad.Switch=true;Interacted=Elapsed;}
                    else if (Act==44) Interacted=Elapsed;
                    else if (G.Nearby.Type==Need && G.Nearby.Id==Want)
                    {G.Pad.Talk=true;Interacted=Elapsed;}
                    else if (Elapsed-CallStart>2.71) Complete(false);
                }
                return;
            }
            if (G.Panel==SCX::Screen::Lift)
            {
                if (Elapsed-Interacted>.799) G.Pad.Choice=FloorTarget;
                return;
            }
            if (G.Panel==SCX::Screen::Talk)
            {
                if (G.LineLeft<-.151f)
                {
                    if (G.ChatMode==0) G.Pad.Choice=0;
                    if (G.ChatMode==-2) G.Pad.Choice=G.Done[7]==1?1:0;
                }
                return;
            }
            if (G.LiftTime>=0.f || G.TrialTime>=0.f || G.PhotoTime>=0.f || G.Crossing || G.bTrialRequested || G.bGrantV01) return;
            if (Elapsed-Interacted<(Lift?1.66:Act==44?T.Reach*.05:BKey?2.17:Act==29?3.61:Act==21?1.325:.809)) return;
            if (Lift) Complete(FVector::Dist(P,Pos(ChildAt(G.Play,TEXT("lifts"),FloorTarget)))<201.);
            else if (BKey) Complete(G.bRobot==(Act==31) && H->Style==(Act==31?32:1));
            else if (Act==42 || Act==43) Complete((G.Car!=nullptr)==(Act==42));
            else if (Act==44) Complete(true);
            else
            {
                const int32 After=Act==20?0:Act==21?1:Act==24?3:Act==25?4:Act==26?5:Act==29?6:
                    Act==32?0:Act==33?1:Act==34?2:Act==35?3:Act==36?5:Act==38?0:Act==39?1:Act==40?2:Act==41?3:Act==45?4:-1;
                Complete(G.Done[JobId]==After && (Act!=29 || (!G.bRobot && G.HasRobot() && G.AtHome() && G.Relay && G.Pilot==G.Hero)));
            }
            return;
        }
        if (T.Mode<=-10 && T.Mode>=-13)
        {
            // Journeys exercise the same controls as the player. An interaction
            // cannot pass simply because the guide reached a target coordinate.
            if (CallMark!=Index) {CallMark=Index;CallStart=Elapsed;Interacted=-1.;}
            const int32 Phase=-10-T.Mode;
            auto Pass=[&](bool OK)
            {
                Check(OK,FString::Printf(TEXT("First errand on foot phase=%d stage=%d option=%d nearby=%d pos=%s elapsed=%.3f"),
                    Phase,G.Done[0],int32(G.Nearby.Type),G.Nearby.Id,*P.ToString(),Elapsed));
                if (!OK) {Index=Markers.Num();Duration=Elapsed+1.09;return;}
                ++Index;LastGain=-1.;BestDistance=1.e10f;
                if (Index==Markers.Num()) Duration=Elapsed+2.37;
            };
            if (Elapsed-CallStart>35. || Elapsed>Duration-.3) {Pass(false);return;}
            if (Interacted<0.)
            {
                float Turn=FMath::FindDeltaAngleDegrees(G.Yaw,(float)Delta.Rotation().Yaw);
                G.Pad.MX=FMath::Clamp(Turn,-Dt*116.f,Dt*116.f)/.165f;
                if (Elapsed-CallStart>.682 && FMath::Abs(Turn)<5.9 && H->GetVelocity().Size2D()<17.)
                {
                    const auto TargetType=Phase==1?SCX::Option::Use:SCX::Option::Person;
                    const int32 TargetId=Phase==2?1:0;
                    if (G.Nearby.Type==TargetType && G.Nearby.Id==TargetId)
                    {
                        G.Pad.Talk=true;Interacted=Elapsed;
                    }
                    else if (Elapsed-CallStart>2.44) Pass(false);
                }
                return;
            }
            if (G.Panel==SCX::Screen::Talk)
            {
                if (G.ChatMode==0 && G.LineLeft<-.17f) G.Pad.Choice=0;
                return;
            }
            if (G.bGettingParcel || G.LeanIn>=0.f) return;
            if (Elapsed-Interacted>(Phase==1?1.722:.715)) Pass(G.Done[0]==Phase);
            return;
        }
        if (BestDistance-D>7.5f || LastGain<0.) { LastGain=Elapsed;BestDistance=D; }
        if (D<T.Reach && FMath::Abs(Delta.Z)<FMath::Max(36.f,.88f*T.Reach))
        {
            Check(true,FString::Printf(TEXT("Traverse %d at t=%.3f pos %s"),Index,Elapsed,*P.ToString()));
            ++Index;LastGain=-1.;BestDistance=1.e10f;
            if (Index==Markers.Num())Duration=Elapsed+.92f;
            return;
        }
        if (Elapsed-LastGain>3.45 || Duration<Elapsed+.08)
        {
            Check(false,FString::Printf(TEXT("Blocked walk at mark %d t=%.2f from %s left %s"),Index,Elapsed,*P.ToString(),*Delta.ToString()));
            Index=Markers.Num();Duration=Elapsed+1.2f;
            return;
        }
        const FVector Unit=Delta.GetSafeNormal2D();
        float Turn=FMath::FindDeltaAngleDegrees(G.Yaw,(float)Unit.Rotation().Yaw);
        G.Pad.MX=FMath::Clamp(Turn,-Dt*158.f,Dt*158.f)/.165f;
        bool Sprint=T.Mode>0 && (T.Reach>=42.f || D>122.f);
        const FVector Forward=FRotator(0,G.Yaw,0).Vector();
        float F=FMath::Clamp(D/(Sprint?117.f:42.f),.56f,1.f);
        G.Pad.Forward=F*FVector::DotProduct(Unit,Forward);
        G.Pad.Right=F*FVector::DotProduct(Unit,FVector::CrossProduct(FVector::UpVector,Forward));
        G.Pad.Run=Sprint;
        // If the same forward key is held into a new pedestrian or a narrow
        // edge, probe the blocking shape before trying a lateral step. Feed
        // only regular movement keys. Time and collision stay continuous.
        if (BypassMark==Index && Elapsed<BypassUntil && D>64. && !H->bFallingNow)
        {
            G.Pad.Run=false;
            G.Pad.Forward=Elapsed<BypassUntil-.31 ? -.08f : .21f;
            G.Pad.Right=BypassSign;
            return;
        }
        if (Elapsed-LastGain>.605 && H->GetVelocity().Size2D()<30. && D>45. && !H->bFallingNow)
        {
            const auto* Body=H->GetCapsuleComponent();
            const auto Origin=H->GetActorLocation();
            const FVector Side=FVector::CrossProduct(FVector::UpVector,Unit);
            const FCollisionShape Probe=FCollisionShape::MakeCapsule(Body->GetScaledCapsuleRadius(),Body->GetScaledCapsuleHalfHeight()-.84f);
            FCollisionQueryParams Filter(SCENE_QUERY_STAT(SCRouteProbe),false,H);
            FHitResult Hit;
            const bool Block=G.W->SweepSingleByChannel(Hit,Origin,Origin+Unit*87.,FQuat::Identity,ECC_Pawn,Probe,Filter);
            if (LastDiagnostic!=Index)
            {
                UE_LOG(LogTemp,Display,TEXT("SC route slow mark=%d time=%.3f collider=%s comp=%s pos=%s normal=%s move=%d accel=%s strength=%.3f"),Index,Elapsed,
                    *GetNameSafe(Hit.GetActor()),*GetNameSafe(Hit.GetComponent()),*Origin.ToString(),*Hit.ImpactNormal.ToString(),int(H->GetCharacterMovement()->MovementMode),*H->GetCharacterMovement()->GetCurrentAcceleration().ToString(),F);
                LastDiagnostic=Index;
            }
            const auto Flank=[&](double Sign)
            {
                FHitResult W;
                return !G.W->SweepSingleByChannel(W,Origin,Origin+Side*Sign*68.,FQuat::Identity,ECC_Pawn,Probe,Filter);
            };
            double Sign=Block && Hit.ImpactNormal.Dot(Side)<0.?-1.:1.;
            if (Elapsed-LastGain>1.95) Sign*=-1.;
            if (!Flank(Sign)) Sign*=-1.;
            if (Flank(Sign))
            {
                G.Pad.Run=false;
                const bool Walker=Block && Cast<ASCRider>(Hit.GetActor())!=nullptr;
                if (Walker && D>97.)
                {
                    BypassMark=Index;
                    BypassUntil=Elapsed+.518;
                    BypassSign=Sign;
                }
                G.Pad.Forward=Walker?-.08f:.13f;
                G.Pad.Right=Sign;
            }
        }
    }
    // Automated road clearance run. This places the starting car once. Every
    // subsequent metre is driven by the normal input / Chaos code path.
    int32 SurveyRoad=-1;
    float PeakLateral=0.f,BestChain=0.f,InitialChain=0.f;
    bool RouteDone=false;
    void RoadTest(FSCRiver& G)
    {
        if (RouteDone || !G.Routes.IsValidIndex(SurveyRoad) || !G.Car)
        {
            G.Pad.Brake=true;return;
        }
        auto* Vehicle=G.Car;
        const auto& R=G.Routes[SurveyRoad];
        float Sq=0.f;
        const FVector Origin=Vehicle->GetActorLocation();
        float S=R.Closest(Origin,Sq);
        if (R.Id.StartsWith(TEXT("QA")) && (S>BestChain+2300.f || S<BestChain-1900.f))
        {
            // The end of a circuit is close to its start. Do not jump
            // between parallel strands when the spatial error is similar.
            float D=MAX_flt;
            const float A=FMath::Max(0.f,BestChain-568.f);
            const float B=FMath::Min(R.Length,BestChain+1558.f);
            for (float U=A;U<B;U+=13.6f)
            {
                const float V=FVector::DistSquared(Origin,R.Get(U));
                if (V<D) {S=U;D=V;}
            }
        }
        const float Speed=Vehicle->SpeedKmh();
        const float Side=FVector::Dist2D(R.Get(S),Origin);
        PeakLateral=FMath::Max(PeakLateral,Side);
        if (S>BestChain+25.f){BestChain=S;LastGain=Elapsed;}
        const float Remain=R.Length-S;
        Segment=1+int32(S/6000.f);
        // Gate detection runs after vehicle input. Cross into the final sphere
        // before checking the challenge state, even on a sloped approach.
        const bool ArrivedAtEnd=Remain<(R.Id.StartsWith(TEXT("QA"))?462.f:840.f);
        const bool Stuck=Elapsed-FMath::Max(LastGain,0.)>14.75 || Side>423.f || FMath::Abs(Origin.Z-R.Get(S).Z)>173.f;
        if (ArrivedAtEnd || Stuck || Elapsed>Duration-1.62)
        {
            Check(ArrivedAtEnd && !Stuck,FString::Printf(TEXT("Chaos route %s reached %.1f/%.1f m, peak lateral %.1f cm, spot %s"),
                *R.Id,S*.01,R.Length*.01,PeakLateral,*Origin.ToString()));
            if (R.Id==TEXT("QARider") || R.Id==TEXT("QALoop"))
                Check(G.Done.IsValidIndex(4) && G.Done[4]==7,
                      FString::Printf(TEXT("Rider assignment reached %d of 7 gates"),G.Done.IsValidIndex(4)?G.Done[4]:-1));
            if (R.Id==TEXT("QALoop") || R.Id==TEXT("QATunnel"))
            {
                const int32 TestCourse=R.Id==TEXT("QALoop") ? 0 : 1;
                Check(G.Challenge<0 && G.Best.IsValidIndex(TestCourse) && G.Best[TestCourse]>0.f,
                    FString::Printf(TEXT("Timed course %d all gates, clock %.2f, next gate %d"),TestCourse,G.Best.IsValidIndex(TestCourse)?G.Best[TestCourse]:0.f,G.Gate));
            }
            RouteDone=true;Duration=Elapsed+1.42;G.Pad.Brake=true;
            return;
        }
        const bool TurnAround=(R.Id==TEXT("QATunnel") && S>56600.f && S<63300.f) ||
                              (R.Id==TEXT("QALoop") && S>101400.f && S<113100.f);
        const float Dist=TurnAround ? FMath::Clamp(295.f+FMath::Max(0.f,Speed)*4.02f,300.f,582.f) :
            FMath::Clamp(376.f+FMath::Max(0.f,Speed)*11.4f,386.f,956.f);
        const FVector Heading=R.Get(S+Dist)-Origin;
        const float Steering=FMath::FindDeltaAngleDegrees((float)Vehicle->GetActorRotation().Yaw,(float)Heading.Rotation().Yaw);
        const float Curve=FMath::Abs(FMath::FindDeltaAngleDegrees(
            (float)R.Dir(S,134.f).Rotation().Yaw,(float)R.Dir(S+1440.f,175.f).Rotation().Yaw));
        float Limit=FMath::Min(Remain*.017f,TurnAround?FMath::Clamp(30.f-Curve*.397f,11.15f,25.f):FMath::Clamp(45.f-Curve*.59f,18.f,43.f));
        // Look down the driving line. Control both pedals with the distance
        // to the *rear bumper* and the projected velocity of the leading car.
        // Using a world-axis ray here would miss the angled eastern junction.
        if (R.Id==TEXT("QALoop") || R.Id==TEXT("QARider") || R.Id==TEXT("east") || R.Id.StartsWith(TEXT("r")))
        {
            const FVector Forward=R.Dir(S,132.f);
            for (const auto& V:G.Traffic)
            {
                const FVector Delta=V.Last-Origin;
                if (FMath::Abs(Delta.Z)>229. || Delta.SizeSquared2D()>FMath::Square(3210.)) continue;
                const float D=FVector::DotProduct(Delta,Forward);
                if (D<198.f) continue;
                const FVector Lead=G.Routes[V.Track].Dir(V.Along,128.);
                float Along=FVector::DotProduct(Lead,Forward);
                if (Along<-.14f) continue;
                const FVector Guide=R.Get(S+D);
                const FVector Sideways=FVector::CrossProduct(FVector::UpVector,R.Dir(S+D,105.f));
                const float SideGap=FMath::Abs((float)FVector::DotProduct(V.Last-Guide,Sideways));
                if (SideGap>130.f+V.Width*.51f || FMath::Abs(Guide.Z-V.Last.Z)>141.) continue;
                const float Gap=D-257.f-V.Length*.5f;
                float Follow=FMath::Max(0.f,Along)*V.Speed*.036f;
                Follow*=FMath::Clamp((Gap-52.f)/237.f,0.f,1.f);
                Follow+=FMath::Max(0.f,Gap-299.f)*.022f;
                Limit=FMath::Min(Limit,Follow);
            }
        }
        G.Pad.Right=FMath::Clamp(Steering*.057f,-.953f,.953f);
        G.Pad.Forward=FMath::Clamp((Limit-Speed)*(Limit<Speed?.163f:.087f),-.94f,.77f);
        G.Pad.Brake=Limit<1.2f && Speed<4.f;
        if (FrameCount%96==0)
            UE_LOG(LogTemp,Display,TEXT("SC Drive %.2fm / %.2f speed=%.1f target %.1f lateral=%.1f cm delta=%.1f"),
                S*.01,R.Length*.01,Speed,Limit,Side,Steering);
    }
    bool Handshake=false,Board=false,Shot=false,Tested=false,KeepHUD=false,PriorBeams=false;
    int32 Warming=0;
    FString Folder,Tag,Stem,Views;
    int32 Segment=-1,Index=0,Numbered=0,Failures=0,Step=0;
    float Warm=9.f,Duration=31.f,Hold=2.7f;
    double Start=0.,Last=0.,Clock=0.,Shift=0.,Finish=0.,Elapsed=0.,Entered=0.;
    int32 FrameCount=0,Observe=0;
    double MinTime=100.,MaxTime=0.,CaptureStart=0.;
    TArray<FString> CameraNames;
    TMap<FString,Obj> Cameras;
    TUniquePtr<SCFilm::AsyncGrab> Grab;
    TUniquePtr<SCFilm::LiveWriter> Writer;
    TSharedPtr<SCFilm::LiveMix,ESPMode::ThreadSafe> Mix;
    FString Clearance=TEXT("seconds,nearest_npc,feet_distance,nearest_canopy,ray_clearance,hero_clip\n");
    FString Cabin=TEXT("frame,sec,slide,seat,rack,head_x,head_y,head_z,eye_x,eye_y,eye_z,hip_x,hip_y,hip_z,wrist_lx,wrist_ly,wrist_lz,wrist_rx,wrist_ry,wrist_rz,knuckle_lx,knuckle_ly,knuckle_lz,knuckle_rx,knuckle_ry,knuckle_rz,heel_lx,heel_ly,heel_lz,heel_rx,heel_ry,heel_rz\n");
    FString Shoes=TEXT("frame,sec,id,style,speed,y,z,left_z,right_z,left_gap,right_gap\n");
    FString Hands=TEXT("frame,sec,streetrole,age,bodyyaw,R_wrist_cm,L_wrist_cm,R_elbow_dist,L_elbow_dist,R_t,L_t\n");
    FString Log=TEXT("frame,seconds,wall_ms,simulation_ms,segment,player_x,player_y,player_z,camera_x,camera_y,camera_z,pitch,yaw,hfov,car,speed_kmh,lights,weather,night,mode\n");
    void WriteLog()
    {
        if (!Markers.IsEmpty())
            FFileHelper::SaveStringToFile(WalkReport,*(Stem+TEXT("_skeleton.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if (Clearance.Len()>150) FFileHelper::SaveStringToFile(Clearance,*(Stem+TEXT("_proximity.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if (Cabin.Len()>360) FFileHelper::SaveStringToFile(Cabin,*(Stem+TEXT("_cabin.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if (Shoes.Len()>140) FFileHelper::SaveStringToFile(Shoes,*(Stem+TEXT("_shoes.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if (Review || Validate) FFileHelper::SaveStringToFile(Hands,*(Stem+TEXT("_hands.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        FFileHelper::SaveStringToFile(Log,*(Stem+TEXT("_telemetry.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
    bool Open(FSCRiver& G)
    {
        auto* Client=G.W->GetGameViewport();
        if (!Client || !Client->GetGameViewport()) return false;
        auto* ScreenView=Client->GetGameViewport();
        const auto Widget=Client->GetGameViewportWidget();
        if (!Widget) return false;
        const auto Viewport=StaticCastSharedPtr<FSceneViewport>(Widget->GetViewportInterface().Pin());
        if (Viewport.Get()!=ScreenView) return false;
        const FIntPoint WH=ScreenView->GetSizeXY();
        if (WH.X<1280 || WH.Y<720) return false;
        Writer=MakeUnique<SCFilm::LiveWriter>();
        if (!Writer->InitFile(Stem+TEXT(".raw"))) return false;
        Grab=MakeUnique<SCFilm::AsyncGrab>(Widget.ToSharedRef(),WH);
        if (auto* Device=G.W->GetAudioDeviceRaw())
        {
            Mix=MakeShared<SCFilm::LiveMix,ESPMode::ThreadSafe>();
            Mix->Samples.Reserve(4200000);
            Device->RegisterSubmixBufferListener(Mix.ToSharedRef(),Device->GetMainSubmixObject());
        }
        if (!Grab->StartCapturingFrames()) return false;
        UE_LOG(LogTemp,Display,TEXT("SC Live framebuffer %dx%d; standalone time; output=%s"),WH.X,WH.Y,*Stem);
        return true;
    }
    void Collect()
    {
        if (Grab && Writer)
        {
            auto Ready=Grab->GetCapturedFrames();
            for (auto& V:Ready) Writer->Push(MoveTemp(V));
        }
    }
    void Close(FSCRiver& G)
    {
        if (Done) return;
        Done=true;
        if (Grab)
        {
            if (!Ending) Grab->StopCapturingFrames();
            Collect(); Grab->Shutdown(); Collect(); Grab.Reset();
        }
        if (Writer)
        {
            Writer->Close();
            FFileHelper::SaveStringToFile(Writer->Index,*(Stem+TEXT("_video.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
            UE_LOG(LogTemp,Display,TEXT("SC Live frames sent=%d written=%d failed=%d"),Numbered,Writer->Count,(int32)(bool)Writer->bError);
            Writer.Reset();
        }
        if (Mix)
        {
            if (auto* Device=G.W->GetAudioDeviceRaw()) Device->UnregisterSubmixBufferListener(Mix.ToSharedRef(),Device->GetMainSubmixObject());
            {
                FScopeLock Guard(&Mix->Lock);
                Mix->bActive=false;
                if (Mix->Samples.Num())
                {
                    FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Mix->Samples.GetData()),Mix->Samples.Num()*4),*(Stem+TEXT(".f32")));
                    FString Notes=FString::Printf(TEXT("rate,channels,samples,first_seconds\n%d,%d,%d,%.7f\n"),Mix->Rate,Mix->Channels,Mix->Samples.Num(),Mix->Start-Start);
                    FFileHelper::SaveStringToFile(Notes,*(Stem+TEXT("_sound.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
                    UE_LOG(LogTemp,Display,TEXT("SC Live mix %d samples at %d Hz %d channels"),Mix->Samples.Num(),Mix->Rate,Mix->Channels);
                }
            }
            Mix.Reset();
        }
        WriteLog();
    }
    void Check(bool Yes,const FString& Note)
    {
        if (Yes) {UE_LOG(LogTemp,Display,TEXT("SC QA PASS %s"),*Note);}
        else {++Failures;UE_LOG(LogTemp,Warning,TEXT("SC QA FAIL %s"),*Note);}
    }
    void Exit(FSCRiver& G)
    {
        Close(G); G.bExitAsked=true;
        UE_LOG(LogTemp,Display,TEXT("SC FINISH %s QA failures=%d wall=%.2f sampled=%d mean=%.3f peak_ms=%.3f"),
            *Tag,Failures,Elapsed,FrameCount,FrameCount/FMath::Max(Elapsed,.001),MaxTime*1000.);
        FPlatformMisc::RequestExit(false,TEXT("ShanCheng::ReviewEnd"));
    }
    void Place(FSCRiver& G,const FString& Key)
    {
        View V=G.Frame;
        if (Cameras.Contains(Key))
        {
            V=SCFilm::Reference(Cameras[Key]);
            if (Key==TEXT("HeroEyes") || Key==TEXT("HeroRim"))
            {
                V.Focus=FVector::DotProduct(G.Hero->Cornea()-V.P,V.R.Vector());
                V.Aperture=6.9f;
            }
        }
        else if (Key.StartsWith(TEXT("Trial")) || Key.StartsWith(TEXT("Angle")) || Key.StartsWith(TEXT("Bulk")) ||
            Key==TEXT("HeadOn") || Key==TEXT("HeadAngle") || Key==TEXT("ChestOn") || Key==TEXT("ChestBack") || Key==TEXT("ChestSide"))
        {
            float YawMark=0.f;
            if (FParse::Value(FCommandLine::Get(),TEXT("SCFaceYaw="),YawMark))
                G.Hero->SetActorRotation(FRotator(0.,YawMark,0.));
            const bool Casting=Key.StartsWith(TEXT("Trial")) || Key.StartsWith(TEXT("Angle")) || Key.StartsWith(TEXT("Bulk"));
            if (!Observe && Casting)
            {
                const FString Slot=Key.Right(1);
                const FString Path=TEXT("/Game/SCStudy/SK_Portrait")+Slot+TEXT(".SK_Portrait")+Slot;
                USkeletalMesh* Candidate=LoadObject<USkeletalMesh>(nullptr,*Path);
                if (Candidate) G.Hero->Dress(1,Candidate,G.Hero->StrideScale,false);
                else UE_LOG(LogTemp,Error,TEXT("Missing audition %s"),*Path);
            }
            G.Hero->bAttending=true;
            G.Hero->GetMesh()->SetMorphTarget(TEXT("Blink"),0.f);
            const FVector Target=G.Hero->Cornea();
            const bool Chest=Key.StartsWith(TEXT("Chest")) || Key.StartsWith(TEXT("Bulk"));
            const float Offset=Key==TEXT("ChestBack")?163.f:Key==TEXT("ChestSide")?-68.f:Chest?-17.f:
                Key==TEXT("HeadAngle") || Key.StartsWith(TEXT("Angle"))?-39.f:1.f;
            const FVector Dir=FRotator(0,G.Hero->GetActorRotation().Yaw+Offset,0.).Vector();
            const FVector Aim=Target-FVector(0,0,Chest?23.:2.58)-G.Hero->GetActorForwardVector()*(Chest?9.:3.);
            V=SCFilm::Look(Aim+Dir*(Chest?181.:109.)+FVector(0,0,Chest?11.:1.86),Aim,Chest?43.6f:34.8f,0,Chest?6.91f:8.17f);
            V.Focus=FVector::DotProduct(Target-V.P,V.R.Vector());
        }
        else if (Key.StartsWith(TEXT("Palm")) || Key.StartsWith(TEXT("Fist")))
        {
            const bool Left=Key.EndsWith(TEXT("L"));
            const bool Palm=Key.StartsWith(TEXT("Palm"));
            const FVector At=G.Hero->GetMesh()->GetSocketLocation(Left?TEXT("middle_01_l"):TEXT("middle_01_r"));
            const auto Face=G.Hero->GetActorTransform().GetRotation();
            const FVector Axis=Face.RotateVector(FVector(Palm?89.:-35.,(Palm?49.:78.)*(Left?-1.:1.),Palm?-21.:4.));
            V=SCFilm::Look(At+Axis,At,26.2f,0,7.11f);
        }
        else if (Key==TEXT("Player") || Key==TEXT("Hero"))
        {
            const FVector P=G.Hero->Feet();
            V=SCFilm::Look(P+FVector(242,129,152),P+FVector(0,0,127),46,0,3.4f);
        }
        else if (Key==TEXT("Meet"))
        {
            const FVector P=G.Folks[0].P;
            V=SCFilm::Look(P+FVector(-172,-114,151),P+FVector(0,0,132),46,0,3.5f);
        }
        else if (Key.StartsWith(TEXT("Cast")) || Key.StartsWith(TEXT("Full")) || Key.StartsWith(TEXT("Look")) || Key.StartsWith(TEXT("Back")) || Key.StartsWith(TEXT("Hats")))
        {
            const int32 Number0=FCString::Atoi(*Key.Mid(4));
            if (!G.Folks.IsValidIndex(Number0)) return;
            const auto& N=G.Folks[Number0];
            const FVector Front=FRotator(0.,Number(N.Info,TEXT("yaw")),0.).Vector();
            const FVector Side=FVector::CrossProduct(FVector::UpVector,Front);
            const bool All=Key.StartsWith(TEXT("Full"));
            const bool Tight=Key.StartsWith(TEXT("Look"));
            const bool Back=Key.StartsWith(TEXT("Back"));
            const bool Hats=Key.StartsWith(TEXT("Hats"));
            const FVector P=N.P+FVector(0,0,(All?101.:Tight?157.:132.)*N.Scale);
            V=SCFilm::Look(P+Front*(All?342.:Tight?114.:213.)+Side*(All?64.:Tight?-49.:-60.)+FVector(0,0,All?37.:Tight?3.:18.),
                P,All?60.f:Tight?36.f:47.f,0.f,Tight?3.7f:4.2f);
            if (All && Number0==3)
            {
                // Look down the gallery aisle from the open side of the columns.
                V=SCFilm::Look(P+FVector(-251.,-67.,43.),P+FVector(0.,0.,-9.),73.f,0.f,5.21f);
            }
            if (Tight && N.Pawn)
            {
                V.Focus=FVector::DotProduct(N.Pawn->Cornea()-V.P,V.R.Vector());
                V.Aperture=4.73f;
            }
            if (Back) V=SCFilm::Look(P-Front*174.+Side*86.+FVector(0,0,32.),P-Front*25.-FVector(0,0,22.),51.f,0.f,4.5f);
            if (Hats) V=SCFilm::Look(P+Front*134.-Side*105.+FVector(0,0,119.),P+FVector(0,0,45.),45.5f,0.f,4.5f);
        }
        else if (Key==TEXT("Portrait"))
        {
            const FVector P=G.Hero->Feet()+FVector(0,0,151.);
            V=SCFilm::Look(P+FVector(136,67,4),P,34.f,0,4.17f);
            V.Focus=FVector::DotProduct(G.Hero->Cornea()-V.P,V.R.Vector());
        }
        else if (Key.StartsWith(TEXT("Auto")) || Key.StartsWith(TEXT("Rear")) || Key.StartsWith(TEXT("Tyre")))
        {
            const int32 Id=FCString::Atoi(*Key.Mid(4));
            if (!G.Cars.IsValidIndex(Id)) return;
            auto* Vehicle=G.Cars[Id];
            const FTransform TT=Vehicle->GetActorTransform();
            const bool Back=Key.StartsWith(TEXT("Rear"));
            const bool Detail=Key.StartsWith(TEXT("Tyre"));
            const float H=Vehicle->bUtility ? 105.f:58.f;
            const FVector P=Detail ? FVector(262,241,H-24.):Back ? FVector(-507,264,H+104.):FVector(429,426,H+56.);
            const FVector Q=Detail ? FVector(135,83,H-18.) : FVector(-1,0,H);
            V=SCFilm::Look(TT.TransformPosition(P),TT.TransformPosition(Q),Detail ? 51.f : 55.f,0,5.4f);
        }
        else if ((Key.StartsWith(TEXT("Driver")) || Key.StartsWith(TEXT("Coupe"))) && !G.Cars.IsEmpty())
        {
            auto* Vehicle=G.Cars[0];
            const FTransform TT=Vehicle->GetActorTransform();
            if (Key.StartsWith(TEXT("Driver")) && !G.Car && !G.Crossing)
            {
                G.Car=Vehicle;
                G.Hero->Ride(true,false);
                G.Hero->SitAmount=1.f;
                Vehicle->Light(true);
                G.bLamp=true;
            }
            auto ShotAt=[&](FVector From,FVector At,float Fov,float FStop=7.4f)
            {
                V=SCFilm::Look(TT.TransformPosition(From),TT.TransformPosition(At),Fov,0,FStop);
            };
            if (Key.EndsWith(TEXT("Dome"))) ShotAt(FVector(21,44,93),FVector(-11,-36,84),74);
            else if (Key.EndsWith(TEXT("Hands"))) ShotAt(FVector(-2,13,87),FVector(29,-38,59),74,12.f);
            else if (Key.EndsWith(TEXT("Palm"))) ShotAt(FVector(2,21,62),FVector(25,-36,57),78,12.f);
            else if (Key.EndsWith(TEXT("Front"))) ShotAt(FVector(289,-36,148),FVector(1,-36,83),28);
            else if (Key.EndsWith(TEXT("Rim"))) ShotAt(FVector(156,55,128),FVector(19,-32,78),49);
            else if (Key.EndsWith(TEXT("Light"))) ShotAt(FVector(315,-146,73),FVector(192,-67,54),46);
            else if (Key.EndsWith(TEXT("Low"))) ShotAt(FVector(529,-357,44),FVector(28,0,57),48);
            else if (Key.EndsWith(TEXT("Back"))) ShotAt(FVector(-478,-306,99),FVector(-92,0,55),54);
            else ShotAt(FVector(55,-213,122),FVector(-5,-39,87),49);
        }
        else if (Key==TEXT("Seat") && !G.Cars.IsEmpty())
        {
            const FVector P=G.Cars[0]->GetActorLocation();
            V=SCFilm::Look(P+FVector(505,-338,123),P+FVector(0,0,79),54);
        }
        else if (Key==TEXT("Start")) return;
        else {UE_LOG(LogTemp,Warning,TEXT("SC No camera %s"),*Key);return;}
        V.bCut=!Shot && Observe<=1;
        G.SetEye(V);
    }
    void Audit(FSCRiver& G);
    void Replay(FSCRiver& G);
    void Lens(FSCRiver& G);
#include "SCReel.inl"
#include "SCMidnightTest.inl"
#include "SCLookTest.inl"
};
void FSCRiver::FilmBegin()
{
    if (!bAuto) return;
    Film=MakeShared<FSCRiverFilm>();
    auto& F=*Film;
    const TCHAR* Cmd=FCommandLine::Get();
    F.Record=FParse::Param(Cmd,TEXT("SCCapture"));
    F.bVista=FParse::Param(Cmd,TEXT("SCVista"));
    F.EveryFrame=FParse::Param(Cmd,TEXT("SCAllFrames"));
    F.Validate=FParse::Param(Cmd,TEXT("SCValidate"));
    F.Review=FParse::Param(Cmd,TEXT("SCReview"));
    F.KeepHUD=FParse::Param(Cmd,TEXT("SCHud"));
    F.Rehearsal=!F.Review && !F.Validate;
    F.Tag=F.Record?TEXT("Record"):F.Review?TEXT("Review"):F.Validate?TEXT("Check"):TEXT("Drive");
    FParse::Value(Cmd,TEXT("SCTag="),F.Tag);
    FParse::Value(Cmd,TEXT("SCNightTest="),F.NightCase);
    F.NightStills=FParse::Param(Cmd,TEXT("SCNightStills"));
    FParse::Value(Cmd,TEXT("SCWarm="),F.Warm);
    FParse::Value(Cmd,TEXT("SCLength="),F.Duration);
    FParse::Value(Cmd,TEXT("SCHold="),F.Hold);
    F.Tag=FPaths::MakeValidFileName(F.Tag);
    FString Root=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("../../Capture"));
    if (FPlatformProperties::RequiresCookedData()) Root=TEXT("D:/ShanCheng/Capture");
    FPaths::CollapseRelativeDirectories(Root);
    F.Folder=F.Review?Root/TEXT("review")/F.Tag:Root/TEXT("runs")/F.Tag;
    IFileManager::Get().MakeDirectory(*F.Folder,true);
    F.Stem=F.Folder/F.Tag;
    for (const auto& V:Items(Data,TEXT("cameras"))) F.Cameras.Add(Str(V->AsObject(),TEXT("id")),V->AsObject());
    F.Views=TEXT("N08+N04+N16+D14+Street+Hero+Seat+Meet+Drive+Tunnel+Start");
    FParse::Value(Cmd,TEXT("SCViews="),F.Views);
    F.Views.ParseIntoArray(F.CameraNames,TEXT("+"),true);
    FString Plan;
    if (FParse::Value(Cmd,TEXT("SCPath="),Plan)) F.LoadMarkers(*this,Plan);
    F.Start=FPlatformTime::Seconds()+F.Warm;F.Last=FPlatformTime::Seconds();
    bHideHUD=!F.KeepHUD;
    if (F.Record)
    {
        FString TrackId;
        if (FParse::Value(Cmd,TEXT("SCReel="),TrackId)) F.ReadReel(TrackId);
        if (FParse::Param(Cmd,TEXT("SCScoreOff"))) bSilent=true;
        F.bCheckGrip=FParse::Param(Cmd,TEXT("SCCheckGrip"));
        if (F.bCheckGrip && Hero && Folks.IsValidIndex(CookIndex))
        {
            Yaw=90.;Hero->PlaceFeet(FVector(11979.826,2.943,34.),Yaw);
            Done[7]=4;
        }
    }
    FString RoadKey;
    if (F.Rehearsal && FParse::Value(Cmd,TEXT("SCWheel="),RoadKey))
    {
        if (!RouteIds.Contains(RoadKey) || Cars.IsEmpty() || !Hero || !PC)
        { F.Check(false,TEXT("Drive route unavailable"));F.Exit(*this);return; }
        F.SurveyRoad=RouteIds.FindChecked(RoadKey);
        if (RoadKey==TEXT("QARider") || RoadKey==TEXT("QALoop"))
        {
            Done[4]=0; Focus=4; Met.Add(4);
        }
        if (RoadKey==TEXT("QATunnel") || RoadKey==TEXT("QALoop"))
        {
            Challenge=RoadKey==TEXT("QATunnel")?1:0; Gate=0;Watch=-1.f;
        }
        F.InitialChain=348.f;
        FParse::Value(Cmd,TEXT("SCStartCM="),F.InitialChain);
        F.BestChain=F.InitialChain;
        Car=Cars[0];Hero->Ride(true,false);Hero->SitAmount=1.f;
        // The road test is spawned at the survey start by Parking().
        PC->Possess(Car);Car->Park(false);bLamp=true;Car->Light(true);
        Yaw=Car->GetActorRotation().Yaw;Pitch=-9.f;DriveAge=0.f;CarTurn=0.f;bCut=true;
        UE_LOG(LogTemp,Display,TEXT("SC Chaos survey road %s spawn %s"),*RoadKey,*Routes[F.SurveyRoad].Get(F.InitialChain).ToString());
    }
    else if (F.Rehearsal && F.Markers.IsEmpty() && !(bViewTest && (bRemoteDemo || bMidnightDemo)))
    {
        Hero->PlaceFeet(FVector(10762,-240,32),6.f);Yaw=7.f;Pitch=-8.f;
    }
    UE_LOG(LogTemp,Display,TEXT("SC Monitor %s duration %.1f warm-up %.1f"),*F.Tag,F.Duration,F.Warm);
}
void FSCRiver::FilmFinish()
{
    Album.Reset();
    if (Film) Film->Close(*this);
    Film.Reset();
}
void FSCRiverFilm::Audit(FSCRiver& G)
{
    if (Elapsed<Shift || G.Crossing || G.LiftTime>=0.f || G.PhotoTime>=0.f || G.bGettingParcel || G.LeanIn>=0.f) return;
    Shift=Elapsed+.45;
    auto PlaceNear=[&](FVector At)
    {
        if (G.Panel==Screen::Talk) G.FinishTalk();
        if (G.Car || G.Crossing) return;
        G.Hero->PlaceFeet(At-FVector(112.,0,0),0.f);
        G.Yaw=0.f;G.Pitch=-10.f;G.bCut=true;
        G.FindNear();
    };
    auto Go=[&](int32 I)
    {
        PlaceNear(G.Folks[I].P);
        Check(G.Nearby.Type==Option::Person && G.Nearby.Id==I,FString::Printf(TEXT("Meet %d near=%d kind=%d"),I,G.Nearby.Id,(int32)G.Nearby.Type));
        G.Activate();
    };
    const auto Visit=[&](FVector At)
    {
        PlaceNear(At+FVector(112.,0.,0.));
        G.FindNear();G.Activate();
    };
    const auto Desk=[&](int32 Id)
    {
        const FVector Facing=FRotator(0.,Number(G.Folks[Id].Info,TEXT("yaw")),0.).Vector();
        const FVector At=G.Folks[Id].P+Facing*(Id==7?201.:124.);
        PlaceNear(At+FVector(112.,0.,0.));
        G.Yaw=(-Facing).Rotation().Yaw;G.FindNear();
        Check(G.Nearby.Type==Option::Person && G.Nearby.Id==Id,FString::Printf(TEXT("Office staff %d choice=%d at %s"),Id,G.Nearby.Id,*At.ToString()));
        G.Activate();
    };
    switch (Step++)
    {
    case 0:
        {
            int32 VoidBelow=0,FloorMismatch=0,FarInvalid=0,Slots=0;
            for (int32 I=0;I<G.Folks.Num();++I)
            {
                auto& Citizen=G.Folks[I];
                if (Citizen.Far && !Citizen.Pawn->GetMesh()->IsVisible()) ++Slots;
                if (Citizen.RangeSlot>=0 && !Citizen.Far) ++FarInvalid;
                const FVector Pt=Citizen.P;
                FHitResult Ground;
                FCollisionQueryParams Request(SCENE_QUERY_STAT(SCFootprint),true,Citizen.Pawn);
                Request.AddIgnoredActor(G.Hero);
                const bool Hit=G.W->LineTraceSingleByChannel(Ground,Pt+FVector(0.,0.,19.),Pt-FVector(0.,0.,64.),ECC_Visibility,Request);
                const double Height=Hit?Pt.Z-Ground.ImpactPoint.Z:999.;
                if (!Hit || FMath::Abs(Height)>(Citizen.Track>=0 ? 12.:4.))
                {
                    if (!Hit) ++VoidBelow;else ++FloorMismatch;
                    UE_LOG(LogTemp,Warning,TEXT("SC Feet actor=%d lane=%d error_cm=%.3f at %s ground %s"),I,Citizen.Track,Height,*Pt.ToString(),*GetNameSafe(Ground.GetActor()));
                }
            }
            Check(VoidBelow==0 && FloorMismatch==0,FString::Printf(TEXT("Cast support missing=%d misplaced=%d"),VoidBelow,FloorMismatch));
            Check(FarInvalid==0 && Slots>50,FString::Printf(TEXT("Crowd distance slots invalid=%d in-use=%d"),FarInvalid,Slots));
        }
        Check(G.Cars.Num()==4 && G.Folks.Num()>=5 && G.Lamps.Num()>150,TEXT("Content inventory"));
        Check(G.Bodies.Contains(1) && G.Hero->GetMesh()->GetAnimInstance()!=nullptr,TEXT("Hero skeletal mesh and animation instance"));
        for (int32 VehicleIndex=0;VehicleIndex<G.Cars.Num();++VehicleIndex)
        {
            TInlineComponentArray<UStaticMeshComponent*> Parts;
            const auto* Vehicle=G.Cars[VehicleIndex];
            Vehicle->GetComponents(Parts);
            bool Shell=false;
            int32 Wheels=0;
            for (auto* Part:Parts)
            {
                const bool Visible=Part && Part->IsRegistered() && Part->IsVisible() && !Part->bHiddenInGame &&
                    Part->GetStaticMesh()!=nullptr && Part->bRenderInMainPass;
                if (!Visible) continue;
                if (Part->GetFName()==TEXT("Hull")) Shell=Part->Bounds.SphereRadius>165.f;
                const auto* Tour=Cast<ASCTouring>(Vehicle);
                const bool Mounted=Tour ? Tour->RollingStock.Contains(Part) :
                    Part->GetAttachSocketName()!=NAME_None && Vehicle->GetMesh()->DoesSocketExist(Part->GetAttachSocketName());
                if (Mounted &&
                    Part->Bounds.SphereRadius>23.f && FMath::Abs(FVector::DotProduct(Part->GetRightVector(),Vehicle->GetActorUpVector()))<.24f) ++Wheels;
            }
            if (const auto* Tour=Cast<ASCTouring>(Vehicle))
                Check(Tour->DriverSide && Tour->DriverSide->GetStaticMesh() && Tour->PassengerSide->GetStaticMesh() &&
                    Tour->TailRibbon && Tour->HeadRibbon,FString::Printf(TEXT("Coupe %d articulated and lit"),VehicleIndex));
            Check(Shell && Wheels==4,FString::Printf(TEXT("Driveable %d exterior=%d visible wheel mounts=%d"),VehicleIndex,(int32)Shell,Wheels));
        }
        Check(G.PCM.Num()>=145,TEXT("All PCM channels"));
        {
        int32 SpokenLines=0;
        bool AllSpeech=true;
        for(int32 I=0;I<SCX::Items(G.Play,TEXT("midnight")).Num();++I)
        {
            const FString Clip=SCX::Str(SCX::ChildAt(G.Play,TEXT("midnight"),I),TEXT("clip"));
            if(Clip.IsEmpty()) continue;
            ++SpokenLines;
            AllSpeech=AllSpeech && G.Articulation.Contains(Clip) && G.PCM.Contains(Clip);
        }
        Check(SpokenLines==32 && AllSpeech && G.Articulation.Num()==104+SpokenLines,TEXT("All facial articulation tracks"));
        }
        Check(G.Glyphs.Num()>=525 && G.Font!=nullptr,TEXT("Chinese text"));
        Check(G.Routes.Num()>=15,TEXT("Roads and footways"));
        Check(G.Cars.Num() && G.Cars[0]->GetMesh()->IsSimulatingPhysics(),TEXT("Chaos registered"));
        G.InspectLight();
        for (const auto& R:G.Routes)
        {
            int32 HitCount=0,Off=0,Total=0;
            float MaxError=0.f;FVector Worst=FVector::ZeroVector;
            for (int32 I=0;I<R.P.Num();I+=3)
            {
                const auto P=R.P[I];++Total;
                FHitResult Hit;
                FCollisionQueryParams Q(SCENE_QUERY_STAT(SCPathCheck),true,G.Hero);
                for (auto* V:G.Cars) Q.AddIgnoredActor(V);
                if (G.W->LineTraceSingleByChannel(Hit,P+FVector(0,0,52),P-FVector(0,0,103),ECC_Visibility,Q))
                {
                    ++HitCount;
                    const float Error=FMath::Abs(Hit.ImpactPoint.Z-P.Z);
                    if (Error>MaxError) {MaxError=Error;Worst=P;}
                    if (Error>18.f) ++Off;
                }
            }
            FString Result=FString::Printf(TEXT("Path %s matched=%d/%d off=%d maxErrorCm=%.2f worst=%s"),*R.Id,HitCount,Total,Off,MaxError,*Worst.ToString());
            Check(HitCount==Total && Off<=FMath::Max(1,Total/16),Result);
        }
        break;
    case 1: Go(0);break;
    case 2: Check(G.Panel==Screen::Talk,TEXT("Talk"));G.Answer(1);break;
    case 3: Check(G.ChatMode==1,TEXT("Aside"));G.Answer(0);break;
    case 4:
        Check(G.Done[0]==0,TEXT("Task accepted"));PlaceNear(Pos(G.Stage(0)));G.Activate();break;
    case 5:
        Check(G.Done[0]==1,TEXT("Pick up pepper"));Go(1);break;
    case 6:
        Check(G.Done[0]==2,TEXT("Shop responds"));Go(0);break;
    case 7:
        Check(G.Done[0]==3,TEXT("First errand completed"));Go(1);G.Answer(0);break;
    case 8: G.FinishTalk();PlaceNear(Pos(ChildAt(G.Play,TEXT("lifts"),0)));G.Activate();break;
    case 9: Check(G.Panel==Screen::Lift,TEXT("Lift menu"));G.Travel(1);break;
    case 10:
        Check(FMath::Abs(G.PlayerFeet().Z-1250.)<20.,TEXT("Fourth floor"));Go(3);break;
    case 11: Go(1);break;
    case 12:
        Check(G.Done[1]==2,TEXT("Food delivery completed"));Go(3);G.Answer(0);break;
    case 13: Go(4);break;
    case 14: PlaceNear(Pos(G.Stage(3)));G.Activate();break;
    case 15: Go(3);break;
    case 16:
        Check(G.Done[3]==3,TEXT("Find lost ticket"));Go(2);G.Answer(0);break;
    case 17: PlaceNear(Pos(G.Stage(2)));G.Activate();break;
    case 18: Check(G.Done[2]==1,TEXT("Album saved"));Go(2);break;
    case 19: Check(G.Done[2]==2,TEXT("Return photo"));G.FinishTalk();G.Travel(2);break;
    case 20:
        Check(FMath::Abs(G.PlayerFeet().Z-4056.)<25.,TEXT("Upper plaza"));
        PlaceNear(Pos(ChildAt(G.Play,TEXT("stamps"),6)));G.Activate();break;
    case 21: Check(G.Collected.Num()==1,TEXT("Visitor stamp"));Go(4);G.Answer(0);break;
    case 22:
        G.FinishTalk();PlaceNear(G.Cars[0]->Door());
        Check(G.NextCar==0,TEXT("Driver door access"));G.Mount();break;
    case 23:
        Check(G.Car && G.PC->GetPawn()==G.Car,TEXT("Possessed vehicle"));if (G.Car) {PriorBeams=G.Car->bBeams;G.Pad.Lamp=true;}
        break;
    case 24:
        if (G.Car)
        {
            Check(G.Car->bBeams!=PriorBeams && G.Car->bBeams==G.bLamp,TEXT("Headlamp switch, first press"));
            G.Pad.Lamp=true;
            G.Car->Input(0.f,0.f,true);
            FTransform Side=G.Bays[0];Side.AddToTranslation(FVector(775,0,0));G.Car->ResetTo(Side);
        }
        Shift=Elapsed+1.1;break;
    case 25:
        if (G.Car)
        {
            Check(G.Car->bBeams==PriorBeams && G.Car->bBeams==G.bLamp,TEXT("Headlamp switch, second press"));
            const FVector Delta=G.Car->GetActorLocation()-G.Bays[0].GetLocation();
            Check((Delta-FVector(775,0,0)).Size2D()<65. && FMath::Abs(Delta.Z)<80.,
                FString::Printf(TEXT("Seated reset settles at offset %s"),*Delta.ToString()));
            G.Car->ResetTo(G.Bays[0]);
        }
        Step=125;Shift=Elapsed+1.1;break;
    case 125:
        if (G.Car)
        {
            const FVector Delta=G.Car->GetActorLocation()-G.Bays[0].GetLocation();
            Check(Delta.Size2D()<65. && FMath::Abs(Delta.Z)<80.,
                FString::Printf(TEXT("Seated reset back to bay %s"),*Delta.ToString()));
        }
        G.Alight();Step=26;break;
    case 26:
        Check(!G.Car && G.PC->GetPawn()==G.Hero,TEXT("Recovered control on foot"));
        G.Hero->PlaceFeet(G.Start,0.f);
        G.Panel=Screen::World; G.Pad.Jump=true;G.Pad.Hold=true;Shift=Elapsed+.19;break;
    case 27: Check(G.Hero->Feet().Z>G.Start.Z+19.f,TEXT("Jump"));break;
    case 28: G.Climate=1;G.Hour=1;Shift=Elapsed+2.6;break;
    case 29: Check(G.Rain>.66f && G.Night<.5f,TEXT("Weather and time transition"));G.Hour=0;G.Climate=0;break;
    case 30: case 31: case 32: case 33:
    {
        const int32 Chat=12+((Step-31)%2);
        const int32 Id=G.Folks.IndexOfByPredicate([&](const auto& N){return N.Chat==Chat;});
        if (Id==INDEX_NONE) {Check(false,TEXT("Performer missing"));break;}
        auto& Artist=G.Folks[Id];
        const FVector Facing=FRotator(0.,Number(Artist.Info,TEXT("yaw")),0.).Vector();
        PlaceNear(Artist.P+FVector(112,0,0)+Facing*131.);
        G.Yaw=(-Facing).Rotation().Yaw;G.FindNear();
        const bool Able=G.Nearby.Type==Option::Chat && G.Nearby.Id==Id;
        if (Able) G.Activate();
        Check(Able && G.Panel==Screen::Talk && Artist.ChatCount==(Step-31)/2+1,
            FString::Printf(TEXT("Street artist %d conversation %d"),Chat,Artist.ChatCount));
        if (G.Panel==Screen::Talk) G.FinishTalk();
        break;
    }
    case 34:
    {
        // Prove reloading is actually reading the save, not residual objects.
        if (!G.bAuto || G.Done.Num()!=8 || G.Best.Num()<2)
        {Check(false,TEXT("Safe journal probe unavailable"));break;}
        G.Done[2]=0;G.Focus=2;G.Collected.Add(3);G.Met.Add(4);G.Best[1]=76.125f;
        G.Hour=3;G.Climate=2;G.bSilent=true;
        G.WriteState();
        G.Done.Reset();G.Best.Reset();G.Collected.Reset();G.Met.Reset();
        G.Focus=-1;G.Hour=0;G.Climate=0;G.bSilent=false;
        G.ReadState();
        Check(G.Done.IsValidIndex(2) && G.Done[2]==0 && G.Focus==2,TEXT("Mission state after save and reload"));
        Check(G.Collected.Contains(3) && G.Met.Contains(4),TEXT("Stamp and conversations after reload"));
        Check(G.Best.IsValidIndex(1) && FMath::IsNearlyEqual(G.Best[1],76.125f),TEXT("Drive record after reload"));
        Check(G.Hour==3 && G.Climate==2 && G.bSilent,TEXT("Light weather sound after reload"));
        break;
    }
    case 35:
        Check(G.Folks.IsValidIndex(G.CookIndex) && G.Bodies.Contains(32) && G.Glyphs.Num()>800,TEXT("Camera story and V01 loaded"));
        G.Form(true,false);Check(!G.bRobot,TEXT("V01 stays locked before delivery"));
        G.Marker=7;
        PlaceNear(G.Start);
        Check(G.DestinationHint().Type==Option::Lift && G.DestinationHint().P.Equals(Pos(ChildAt(G.Play,TEXT("lifts"),0)),1.),TEXT("To Vanso via Hongyadong 1F"));
        G.Travel(2);break;
    case 36:
        Check(G.DestinationHint().Type==Option::Lift && G.DestinationHint().P.Equals(Pos(ChildAt(G.Play,TEXT("lifts"),3)),1.),TEXT("To Vanso via Cangbai 11F"));
        Visit(Pos(ChildAt(G.Play,TEXT("lifts"),3)));break;
    case 37:
        Check(G.InStudio(),TEXT("Office elevator 28F"));Desk(7);G.Answer(1);break;
    case 38:
        Check(G.Talker==7 && G.ChatMode==1,TEXT("First person alternate dialogue"));G.Answer(0);G.FinishTalk();
        Visit(Pos(G.Stage(7)));break;
    case 39:
        Check(G.Done[7]==1 && G.OutfitItem==4 && G.Hero->ParcelMesh.IsValid(),TEXT("Camera box in hand"));
        Visit(Pos(ChildAt(G.Play,TEXT("lifts"),4)));break;
    case 40:
        Check(Floor(G.PlayerFeet().Z)==11,TEXT("Studio street exit"));G.Travel(0);break;
    case 41:
        Visit(Pos(G.Stage(7)));Check(G.Talker==G.CookIndex && G.ChatMode==-2,TEXT("Vendor discusses scope"));G.Answer(0);break;
    case 42:
        Check(G.Done[7]==1 && G.ChatMode==-2,TEXT("No filming customers"));G.Answer(1);break;
    case 43:
        Check(G.Done[7]==2 && G.ChatMode==-2,TEXT("Counter framing agreed"));G.Answer(1);break;
    case 44:
        Check(G.Done[7]==2 && G.ChatMode==-2,TEXT("Wearer keeps the controls"));G.Answer(0);break;
    case 45:
        Check(G.Done[7]==3,TEXT("Vendor agrees to test"));G.FinishTalk();G.FindNear();G.Activate();break;
    case 46:
    {
        auto* Device=G.Sets.FindRef(TEXT("Move_headcam"));
        FTransform Head;const bool Fitted=Device && Device->IsVisible() && Device->GetInstanceTransform(0,Head,true);
        Check(G.Done[7]==4 && Fitted && G.Folks.IsValidIndex(G.CookIndex) && FVector::Dist(Head.GetLocation(),G.Folks[G.CookIndex].P)<205.,TEXT("Fitted camera follows head"));
        G.FinishTalk();Shift=Elapsed+1.1;break;
    }
    case 47:
        Check(G.TrialTime>0.f && G.Frame.R.Pitch<-11.f,TEXT("Lens faces worktop"));G.EndTrial();
        G.FindNear();G.Activate();break;
    case 48:
        Check(G.Done[7]==5 && !G.HasRobot(),TEXT("Trial approved and pending return"));G.FinishTalk();G.Travel(4);break;
    case 49: Desk(7);G.FinishTalk();break;
    case 50:
        Check(G.Done[7]==6 && G.HasRobot() && G.AtHome() && !G.bRobot && G.Hero==G.Pilot && G.Relay && G.Relay!=G.Pilot && G.Relay->Style==32,TEXT("Home operator and parked V01 are separate"));
        Check(G.Relay && FVector::Dist(G.Relay->Feet(),G.Pilot->Feet())>10000.,TEXT("Operator is over 100m away"));
        G.Pad.Robot=true;break;
    case 51:
        Check(G.bRobot && G.Hero==G.Relay && G.Hero->Style==32 && G.PC->GetPawn()==G.Relay,TEXT("B takes remote control of V01"));G.Pad.Robot=true;break;
    case 52:
        Check(!G.bRobot && G.Hero==G.Pilot && G.AtHome() && G.Hero->Style==1,TEXT("B returns to operator at home"));G.Form(true,false);G.WriteState();G.Form(false,false);G.Done[7]=-1;
        G.ReadState();
        Check(G.HasRobot() && G.bRobot && G.Hero->Style==32,TEXT("Remote session and head-camera story persist"));Desk(5);G.Answer(0);break;
    case 53:
        Check(G.Done[5]==0,TEXT("Sound job accepted"));Visit(Pos(G.Stage(5)));break;
    case 54:
        Check(G.Done[5]==1,TEXT("Recorder picked up"));Visit(Pos(G.Stage(5)));break;
    case 55:
        Check(G.Done[5]==2,TEXT("Recorded market"));Visit(Pos(G.Stage(5)));break;
    case 56:
        Check(G.Done[5]==3,TEXT("Recorded river"));Visit(Pos(G.Stage(5)));break;
    case 57:
        Check(G.Done[5]==4,TEXT("Both excerpts played at the studio"));Desk(5);G.FinishTalk();break;
    case 58:
        Check(G.Done[5]==5,TEXT("Sound installation delivered"));Desk(6);G.Answer(0);break;
    case 59:
        Check(G.Done[6]==0,TEXT("Window photo accepted"));Go(3);break;
    case 60:
        Check(G.Done[6]==1,TEXT("Brief from office editor on fourth floor"));Visit(Pos(G.Stage(6)));break;
    case 61:
        Check(G.Done[6]==2 && IFileManager::Get().FileSize(*G.ExhibitFile())>4096,TEXT("Window photograph saved separately"));Desk(6);break;
    case 62:
        Check(G.Done[6]==3 && G.Sets.FindRef(TEXT("Move_GalleryPrint")),TEXT("Exhibition installed"));G.FinishTalk();
        PlaceNear(G.Cars[0]->Door());G.Mount();break;
    case 63:
        Check(G.Car && G.PC->GetPawn()==G.Car && G.Hero->Style==32,TEXT("V01 drives vehicle"));G.Alight();break;
    case 64:
        Check(!G.Car && G.Hero->Style==32 && G.PC->GetPawn()==G.Hero,TEXT("V01 regains movement"));
        break;
    default: Exit(G);break;
    }
}
void FSCRiverFilm::Replay(FSCRiver& G)
{
    const float T=Elapsed;
    auto Forward=[&](const FVector& Point,bool Run)
    {
        const FVector Heading=(Point-G.PlayerFeet()).GetSafeNormal2D();
        const FVector ForwardDir=FRotator(0,G.Yaw,0).Vector();
        G.Pad.Forward=FVector::DotProduct(Heading,ForwardDir);
        G.Pad.Right=FVector::DotProduct(Heading,FVector::CrossProduct(FVector::UpVector,ForwardDir));
        G.Pad.Run=Run;
    };
    if (T>4.39 && T<8.70 && !Handshake)
    {
        const FVector At=G.Folks[0].P;
        if (FVector::Dist2D(G.PlayerFeet(),At)>187.) Forward(At,false);
        else if (T>=8.01) {G.Pad.Talk=true;Handshake=true;}
    }
    if (T>=8.71 && T<9.35 && !Handshake) {G.Pad.Talk=true;Handshake=true;}
    if (T>=14.71 && G.Panel==Screen::Talk) G.Pad.Back=true;
    if (T>=14.77 && T<20.42 && !G.Car && !G.Crossing)
    {
        const auto* Vehicle=G.Cars[0];
        const float Delta=FVector::Dist2D(G.PlayerFeet(),Vehicle->Door());
        const FVector Shoulder=Vehicle->GetActorTransform().TransformPosition(FVector(-66.,171.,0.));
        if (G.PlayerFeet().Y>Shoulder.Y+6.) Forward(Shoulder,true);
        else if (Delta>329. || G.NextCar!=0) Forward(Vehicle->Door()+FVector(-26,0,0),T<16.49);
        else if (!Board || Delta<338.) {G.Pad.Switch=true;Board=true;}
    }
    if (G.Car && !G.Crossing)
    {
        const auto& Lane=G.Routes[G.RouteIds.FindChecked(TEXT("r02"))];
        float Error;
        float Along=Lane.Closest(G.Car->GetActorLocation(),Error);
        float Limit=41.f;
        float AimDistance=FMath::Clamp(540.f+FMath::Abs(G.Car->SpeedKmh())*16.f,540.f,1470.f);
        FVector Aim=Lane.Get(Along+AimDistance);
        if (G.Car->GetActorLocation().X>18370. && G.RouteIds.Contains(TEXT("east")))
        {
            const auto& Road=G.Routes[G.RouteIds.FindChecked(TEXT("east"))];
            float StartS=Road.Closest(G.Car->GetActorLocation(),Error);
            Aim=Road.Get(StartS+AimDistance*.78f);
            Limit=34.f;
        }
        float Angle=FMath::FindDeltaAngleDegrees((float)G.Car->GetActorRotation().Yaw,(float)(Aim-G.Car->GetActorLocation()).Rotation().Yaw);
        G.Pad.Right=FMath::Clamp(Angle*.052f,-.87f,.87f);
        G.Pad.Forward=FMath::Clamp((Limit-G.Car->SpeedKmh())*.069f,-.4f,.75f);
        if (T>26.1) {G.Pad.Forward=0.f;G.Pad.Brake=true;}
    }
    if (auto* Tour=Cast<ASCTouring>(G.Car))
    {
        for (int I=0;I<Tour->RollingStock.Num();++I)
        {
            const auto* Rim=Tour->RollingStock[I].Get();
            FVector D=Tour->GetActorTransform().InverseTransformPosition(Rim->Bounds.Origin)-Tour->HubRest[I];
            if (D.Size2D()>5. || FMath::Abs(D.Z)>27. || FMath::Abs(FVector::DotProduct(Rim->GetRightVector(),Tour->GetActorUpVector()))>.18)
            {
                if (!WheelFault) Check(false,FString::Printf(TEXT("Displaced wheel %d delta %s"),I,*D.ToString()));
                WheelFault=true;
            }
        }
    }
    if (T>23.2f && !Tested)
    {
        Tested=true;
        Check(Handshake,TEXT("Conversation input"));
        Check(G.Car!=nullptr,TEXT("Recording driving"));
        Check(G.Car && FMath::Abs(G.Car->SpeedKmh())>3.f,TEXT("Physical vehicle speed"));
    }
}
void FSCRiverFilm::Lens(FSCRiver& G)
{
    const float T=Elapsed;
    if (bVista)
    {
        // Real-time survey in world metres. Prewarm one end of each move
        // before the recording clock starts to settle temporal reflections.
        struct Move
        {
            double Start;
            FVector From,To,LookAt,LookTo;
            float Wide,Tight;
        };
        static const Move Shots[]={
            {0.,{202.,-76.2,51.},{179.,-63.,44.},{112.,30.,34.8},{94.,30.,26.4},70.f,63.f},
            {5.4,{66.,27.,158.4},{44.4,35.8,146.3},{35.,102.,140.6},{34.6,103.,141.8},49.6f,43.3f},
            {10.9,{-16.84,117.,154.61},{-2.2,128.24,143.3},{-50.17,191.8,147.23},{-40.,192.4,144.42},51.6f,44.73f},
            {15.7,{-18.4,-28.35,61.7},{-53.91,-22.32,72.6},{-115.,93.,65.4},{-141.6,94.,70.9},76.14f,79.87f},
            {20.2,{39.3,67.23,173.4},{15.3,74.2,164.65},{-94.,348.,145.18},{-124.,337.,139.2},68.7f,73.85f},
            {24.5,{115.6,-705.,38.6},{133.4,-767.5,41.},{123.4,25.,30.1},{139.,28.,30.93},23.04f,27.2f}
        };
        int32 Id=0;
        if (T<-3.) Id=FMath::Clamp(1+FMath::FloorToInt((-T-3.)/3.),1,5);
        else while (Id<5 && T>=Shots[Id+1].Start) ++Id;
        const Move& S=Shots[Id];
        const double End=Id<5?Shots[Id+1].Start:31.;
        const double U=T<0.?(Id?.43:0.):FMath::Clamp((T-S.Start)/(End-S.Start),0.,1.);
        const double W=U*.72+.28*U*U*(3.-2.*U);
        View LensView=SCFilm::Look(FMath::Lerp(S.From,S.To,W)*100.,FMath::Lerp(S.LookAt,S.LookTo,W)*100.,
            FMath::Lerp(S.Wide,S.Tight,float(W)),0.f,6.7f);
        LensView.bCut=Id!=Segment;
        Segment=Id; G.SetEye(LensView); return;
    }
    // Preload the actual views before measuring. All recorded frames still use the wall clock.
    const int32 ShotId=T<-13.6f ? 3:T<-10.8f ? 4:T<-8.7f ? 1:T<-6.1f ? 2:T<-3.34f ? 5:T<4.53?0:T<8.01?1:T<14.41?2:T<17.41?3:T<25.9?4:5;
    const bool Cut=ShotId!=Segment;
    Segment=ShotId;
    View V=G.Frame;
    if (Segment==0 && Cameras.Contains(TEXT("N08")))
    {
        const Obj J=Cameras[TEXT("N08")];
        const float U=FMath::Clamp(T/4.53f,0.f,1.f);
        const FVector P=Pos(J,TEXT("loc"))+FVector(-64.-U*209.,-697.+U*851.,(1.-U)*394.+91.);
        V=SCFilm::Look(P,Pos(J,TEXT("aim"))+FVector(-257.*U,0,-488.-179.*U),Number(J,TEXT("hfov"),71.)+3.23f-1.54f*U);
    }
    else if (Segment==2 && (G.Panel==Screen::Talk || T<0.f))
    {
        const FVector To=G.Folks[0].P+FVector(0,0,135);
        const float U=FMath::Clamp((T-8.01f)/6.40f,0.f,1.f);
        const float Push=Ease(U);
        const FVector P=To+FVector(-264.+74.*Push,-164.+43.*Push,16.+4.*U);
        V=SCFilm::Look(P,To+FVector(-12.,8.,-5.+14.*Push),51.6f-14.9f*Push,0.f,4.27f);
        if (G.Folks[0].Pawn) V.Focus=FVector::DotProduct(G.Folks[0].Pawn->Cornea()-V.P,V.R.Vector());
    }
    else if ((Segment==3 || Segment==4) && !G.Cars.IsEmpty() && !G.Car)
    {
        const FTransform C=G.Cars[0]->GetActorTransform();
        // The follow camera keeps tracking during both inserts, so the next
        // movement uses its actual position. No time or movement is skipped.
        if (Segment==3)
        {
            const float U=T<0.f?.47f:FMath::Clamp((T-14.41f)/3.f,0.f,1.f);
            const FVector At=G.Hero->Feet()+FVector(0,0,102);
            const double S=1.-U;
            const FVector Arc=FVector(-707,638,184)*(S*S*S)+FVector(-582,567,682)*(3.*S*S*U)
                +FVector(-574,238,609)*(3.*S*U*U)+FVector(-455,-235,149)*(U*U*U);
            const FVector P=C.TransformPosition(Arc);
            V=SCFilm::Look(P,FMath::Lerp(At,C.TransformPosition(FVector(-169.,-42.,71.)),.036+.154*U*U),51.81f+11.78f*U-25.04f*U*(1.f-U),0.f,4.64f);
        }
        else
        {
            const float U=T<0.f?.47f:FMath::Clamp((T-17.41f)/3.6f,0.f,1.f);
            const FVector P=C.TransformPosition(FVector(-379.+U*154.,-412.-56.*U,137.+16.*U));
            const FVector Aim=C.TransformPosition(FVector(-111.+115.*U,-119.+U*42.,79.-U*12.));
            V=SCFilm::Look(P,Aim,54.f-6.f*U,0.f,4.97f);
        }
    }
    else if (Segment==5)
    {
        float U=FMath::Clamp((T-25.9f)/5.f,0.f,1.f);
        FVector Target(9800,2020,1050);
        V=SCFilm::Look(FVector(11806.-U*746.,-24200.-U*6500.,1373.+625.*U),Target,54.9f+3.1f*U);
    }
    V.bCut=V.bCut || Cut;G.SetEye(V);
}
void FSCRiver::FilmInput(float Dt)
{
    if (!Film) return;
    const Control Hardware=Pad;
    auto& F=*Film;Pad=Control();
    const double Now=FPlatformTime::Seconds();
    double Delta=Now-F.Last;F.Last=Now;
    F.Clock=Now;F.Elapsed=Now-F.Start;
    if (F.Ending)
    {
        F.Collect();
        if (!F.Grab || !F.Grab->HasOutstandingFrames() || Now-F.Finish>2.5)
            F.Exit(*this);
        return;
    }
    if (!F.Running && F.Warming<100 && F.Warm>3.f)
    {
        ++F.Warming;
        if (F.Warming==36 && F.SurveyRoad>=0 && Car)
        {
            const auto& TestLane=Routes[F.SurveyRoad];
            F.Check(FVector::Dist2D(Car->GetActorLocation(),TestLane.Get(F.InitialChain))<189.,TEXT("Road test at surveyed start"));
            Car->Park(false);Car->Light(true);Yaw=Car->GetActorRotation().Yaw;Pitch=-8.f;CarTurn=0.f;bCut=true;
            UE_LOG(LogTemp,Display,TEXT("SC Chaos survey start %s at %s"),*TestLane.Id,*Car->GetActorLocation().ToString());
        }
        if (F.Elapsed>-3.1) { F.Start=Now+3.1;F.Elapsed=-3.1; }
    }
    if (F.Record && !F.Grab && F.Elapsed>=-2.65)
    {
        if (!F.Open(*this)) {F.Check(false,TEXT("Live capture unavailable"));F.Exit(*this);return;}
    }
    if (F.Elapsed<0.) return;
    if (!F.Running)
    {
        F.Running=true;
        F.Start=Now; F.Elapsed=0.;
        if (F.Mix) {FScopeLock Guard(&F.Mix->Lock);F.Mix->bActive=true;}
        InspectLight();
        auto* Viewport=W->GetGameViewport();
        if (Viewport && Viewport->GetGameViewport())
        {
            auto WH=Viewport->GetGameViewport()->GetSizeXY();
            UE_LOG(LogTemp,Display,TEXT("SC MEASURE start size=%dx%d frame=%llu"),WH.X,WH.Y,(uint64)GFrameCounter);
        }
    }
    if (F.FrameCount>0)
    {
        F.MaxTime=FMath::Max(F.MaxTime,Delta); F.MinTime=FMath::Min(F.MinTime,Delta);
    }
    if (F.Validate) F.Audit(*this);
    else if (F.Rehearsal)
    {
        if (F.Elapsed>F.Duration)
        {
            if (bViewTest) F.Check(false,TEXT("Camera menu test timed out"));
            if (F.NightCase>0 && !F.YSCompleted) F.Check(false,TEXT("Midnight timed out before returning from the story"));
            F.Ending=true; F.Finish=Now;
            if (F.Grab) F.Grab->StopCapturingFrames();
            if (F.Mix) {FScopeLock Guard(&F.Mix->Lock);F.Mix->bActive=false;}
            if (!F.Record) F.Exit(*this);
            return;
        }
        if (bViewTest) F.ViewInput(*this,Hardware,Dt);
        else if (F.NightCase>0) F.MidnightInput(*this);
        else if (F.bCheckGrip)
        {
            if (F.Step==0 && F.Elapsed>.27)
            {
                BeginTrial();F.Step=1;
            }
            if (F.Step==1 && F.Elapsed>6.85)
            {
                F.Check(TrialTime>6.f && Frame.R.Pitch<-11.f,TEXT("Full serving cycle under the fitted camera"));
                F.Step=2;
            }
            if (F.Step==2 && F.Elapsed>7.55)
            {
                F.Check(TrialTime<0.f,TEXT("Fitted camera returns to player"));
                F.Step=3;
            }
        }
        else if (F.SurveyRoad>=0) F.RoadTest(*this);
        else if (!F.Markers.IsEmpty()) F.Traverse(*this,Dt);
        else if (!F.bVista) F.Replay(*this);
    }
    if (bExitAsked) return;
    if (F.Review || F.Validate || !F.Markers.IsEmpty())
    {
        auto TraceShoe=[&](ASCRider* Actor,int32 Id)
        {
            if (!Actor || Actor->bSeated || (Id>=0 && !Actor->GetMesh()->WasRecentlyRendered(.21f))) return;
            const FVector FeetPos=Actor->Feet();
            double Z[2]={},Gap[2]={};
            for (int32 I=0;I<2;++I)
            {
                FVector Shoe=Actor->SolePoint(I!=0);
                Z[I]=Shoe.Z-FeetPos.Z;
                FHitResult Hit;
                FCollisionQueryParams Q(SCENE_QUERY_STAT(SCSoleTrace),false,Actor);
                const bool Floor=W->LineTraceSingleByChannel(Hit,Shoe+FVector(0,0,12.),Shoe-FVector(0,0,42.),ECC_Visibility,Q);
                Gap[I]=Floor && Hit.ImpactNormal.Z>.54 ? Shoe.Z-Hit.ImpactPoint.Z:999.;
            }
            F.Shoes+=FString::Printf(TEXT("%d,%.5f,%d,%d,%.3f,%.3f,%.3f,%.4f,%.4f,%.4f,%.4f\n"),
                F.FrameCount,F.Elapsed,Id,Actor->Style,Actor->MovementSpeed,FeetPos.Y,FeetPos.Z,Z[0],Z[1],Gap[0],Gap[1]);
        };
        TraceShoe(Hero,-1);
        if (F.Review && F.FrameCount%4==0)
            for (int32 I=0;I<FMath::Min(5,Folks.Num());++I) TraceShoe(Folks[I].Pawn,I);
    }
    if (F.Review || F.Validate)
    {
        for (auto& Local:Folks) if (Local.Pawn && Local.Pawn->CounterAge>0.f)
        {
            auto* B=Local.Pawn;
            auto* Skin=B->GetMesh();
            auto Joint=[&](const TCHAR* K){return Skin->GetSocketLocation(FName(K));};
            FVector Center=Joint(TEXT("spine_03"));
            FVector r=Joint(TEXT("hand_r")),l=Joint(TEXT("hand_l"));
            F.Hands+=FString::Printf(TEXT("%d,%.6f,%d,%.4f,%.2f,%.4f,%.4f,%.1f,%.1f,%.2f,%.2f\n"),
                F.FrameCount,F.Elapsed,B->StreetRole,B->CounterAge,Local.Facing,FVector::Dist(r,B->RightTarget),FVector::Dist(l,B->LeftTarget),
                FVector::Dist(Joint(TEXT("lowerarm_r")),Center),FVector::Dist(Joint(TEXT("lowerarm_l")),Center),
                r.Z,l.Z);
        }
    }
    if ((Crossing || Car) && Hero && Hero->GetMesh())
    {
        const auto* Vehicle=Crossing?Crossing:Car;
        const FTransform Into=Vehicle->GetActorTransform();
        const auto* Body=Hero->GetMesh();
        auto Probe=[&](const TCHAR* Bone) {return SCFilm::RowVector(Into.InverseTransformPosition(Body->GetSocketLocation(FName(Bone))));};
        F.Cabin+=FString::Printf(TEXT("%d,%.6f,%.4f,%.4f,%.3f,%s,%s,%s,%s,%s,%s,%s,%s,%s\n"),
            F.FrameCount,F.Elapsed,Hero->SlideSeat,Hero->SitAmount,Vehicle->SteeringRack,*Probe(TEXT("head")),
            *SCFilm::RowVector(Into.InverseTransformPosition(Hero->Cornea())),*Probe(TEXT("pelvis")),
            *Probe(TEXT("hand_l")),*Probe(TEXT("hand_r")),*Probe(TEXT("middle_01_l")),*Probe(TEXT("middle_01_r")),
            *Probe(TEXT("foot_l")),*Probe(TEXT("foot_r")));
    }
    F.Log+=FString::Printf(TEXT("%d,%.7f,%.4f,%.4f,%d,%s,%s,%.2f,%.2f,%.2f,%d,%.2f,%d,%d,%.3f,%d\n"),
        F.FrameCount++,F.Elapsed,Delta*1000.,Dt*1000.f,F.Segment,*SCFilm::RowVector(PlayerFeet()),*SCFilm::RowVector(Frame.P),
        Frame.R.Pitch,Frame.R.Yaw,Frame.Fov,Cars.Find(Car),Car?Car->SpeedKmh():Hero->MovementSpeed*.036f,Lit,Climate,Night,(int32)Panel);
    if (F.FrameCount%199==0) UE_LOG(LogTemp,Display,TEXT("SC Live t %.2fs frame=%d speed %.2f window=%s"),
        F.Elapsed,F.FrameCount,Car?Car->SpeedKmh():Hero->MovementSpeed*.036f,*PlayerFeet().ToString());
}
void FSCRiver::FilmView(float Dt)
{
    if (!Film || Film->Ending || Film->Done) return;
    auto& F=*Film;
    if (F.Review)
    {
        if (!F.CameraNames.IsValidIndex(F.Index)) {F.Exit(*this);return;}
        FString Key=F.CameraNames[F.Index];
        F.Place(*this,Key);
        F.Segment=F.Index;
        ++F.Observe;
        if (!F.Running) return;
        if (F.Elapsed>F.Shift+F.Hold && F.Observe>8 && !F.Shot && !FScreenshotRequest::IsScreenshotRequested())
        {
            FString Path=F.Folder/(FPaths::MakeValidFileName(Key)+TEXT(".png"));
            FScreenshotRequest::RequestScreenshot(Path,false,false,false);
            UE_LOG(LogTemp,Display,TEXT("SC Screenshot %s camera=%s angle=%s hfov=%.2f"),*Path,*Frame.P.ToString(),*Frame.R.ToString(),Frame.Fov);
            F.Shot=true; F.Entered=F.Elapsed;
        }
        if (F.Shot && F.Elapsed>F.Entered+.215 && !FScreenshotRequest::IsScreenshotRequested())
        {
            F.Shift=F.Elapsed;F.Observe=0;F.Shot=false; ++F.Index; bCut=true;
        }
        return;
    }
    if (F.Validate || bViewTest) return;
    if (F.NightCase>0 && F.Running && F.NightStills) F.NightPlate(*this);
    if (F.NightCase==0 && !F.ReelView(*this) && F.Markers.IsEmpty() && F.SurveyRoad<0) F.Lens(*this);
    if (F.Running && Hero && !Car)
    {
        const FVector P=Hero->Feet();
        double Distance=99999.,Ray=99999.;
        int32 Person=-1,Canopy=-1;
        FVector Segment=(Hero->Cornea()-Frame.P);
        for (int32 J=0;J<Folks.Num();++J)
        {
            const auto& Walker=Folks[J];
            if (!Walker.Pawn || FMath::Abs(Walker.P.Z-P.Z)>124.) continue;
            double D=FVector::Dist2D(P,Walker.P);
            if (D<Distance) {Person=J;Distance=D;}
            if (!Walker.bWasSheltered || D>499.) continue;
            if (Walker.CanopyRadius<1.f) continue;
            const FVector Parasol=Walker.RainCentre;
            const double A=FVector::DotProduct(Parasol-Frame.P,Segment)/FMath::Max(1.,Segment.SizeSquared());
            if (A<=.01 || A>1.) continue;
            FVector Offset=Parasol-(Frame.P+Segment*A);
            Offset+=Walker.RainNormal*FVector::DotProduct(Offset,Walker.RainNormal)*1.79;
            if (Offset.Size()<Ray) {Ray=Offset.Size();Canopy=J;}
        }
        F.Clearance+=FString::Printf(TEXT("%.4f,%d,%.2f,%d,%.2f,%.2f\n"),F.Elapsed,Person,Distance,Canopy,Ray,Segment.Size());
    }
    if (F.Grab && F.Running)
    {
        F.Collect();
        if (F.EveryFrame || F.Elapsed+0.00024>=(double)F.Numbered/30.)
        {
            F.Grab->CaptureThisFrame(MakeShared<SCFilm::FrameId,ESPMode::ThreadSafe>(F.Elapsed,F.FrameCount));
            ++F.Numbered;
        }
    }
}

