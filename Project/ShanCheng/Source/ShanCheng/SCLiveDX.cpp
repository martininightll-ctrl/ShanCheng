#include "SCLiveDX.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformFileManager.h"
#include "Misc/Paths.h"

#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
THIRD_PARTY_INCLUDES_START
#include <d3d12.h>
#include <nvEncodeAPI.h>
THIRD_PARTY_INCLUDES_END
#include "Windows/HideWindowsPlatformTypes.h"
#endif

struct FSCLiveDX::FState
{
    TUniquePtr<IFileHandle> Output;
    FString Prefix,Mux;
#if PLATFORM_WINDOWS
    void* Dll=nullptr;
    void* Encoder=nullptr;
    NV_ENCODE_API_FUNCTION_LIST API{};
    ID3D12Fence* InFence=nullptr;
    ID3D12Fence* OutFence=nullptr;
    ID3D12Resource* Readback=nullptr;
    NV_ENC_REGISTERED_PTR OutReg=nullptr;
    TMap<void*,NV_ENC_REGISTERED_PTR> Inputs;
    int32 Count=0;
    bool bFinished=false;
    bool bStarted=false;
    bool bTenBit=true;
    NV_ENC_BUFFER_FORMAT Fmt=NV_ENC_BUFFER_FORMAT_ABGR10;

    bool Check(NVENCSTATUS Status,const TCHAR* Op)
    {
        if (Status==NV_ENC_SUCCESS) return true;
        const char* More=(Encoder && API.nvEncGetLastErrorString)?API.nvEncGetLastErrorString(Encoder):nullptr;
        UE_LOG(LogTemp,Error,TEXT("SC LiveDX %s NVENC error %d %s"),Op,int(Status),More?UTF8_TO_TCHAR(More):TEXT(""));
        return false;
    }
    bool Register(void* Resource,uint32 Width,uint32 Height,bool IsOutput,NV_ENC_REGISTERED_PTR& Registered)
    {
        NV_ENC_REGISTER_RESOURCE R{};
        R.version=NV_ENC_REGISTER_RESOURCE_VER;
        R.resourceType=NV_ENC_INPUT_RESOURCE_TYPE_DIRECTX;
        R.resourceToRegister=Resource;
        R.width=Width;R.height=Height;
        R.bufferFormat=IsOutput ? NV_ENC_BUFFER_FORMAT_U8:Fmt;
        R.bufferUsage=IsOutput ? NV_ENC_OUTPUT_BITSTREAM:NV_ENC_INPUT_IMAGE;
        if (!Check(API.nvEncRegisterResource(Encoder,&R),IsOutput?TEXT("register bitstream"):TEXT("register image"))) return false;
        Registered=R.registeredResource;
        return Registered!=nullptr;
    }
    bool Init(ID3D12Device* Dev,FIntPoint WH)
    {
        if (!Dev) return false;
        Dll=FPlatformProcess::GetDllHandle(TEXT("nvEncodeAPI64.dll"));
        if (!Dll) return false;
        typedef NVENCSTATUS (NVENCAPI *CreateFn)(NV_ENCODE_API_FUNCTION_LIST*);
        CreateFn Make=reinterpret_cast<CreateFn>(FPlatformProcess::GetDllExport(Dll,TEXT("NvEncodeAPICreateInstance")));
        API.version=NV_ENCODE_API_FUNCTION_LIST_VER;
        if (!Make || !Check(Make(&API),TEXT("create function list"))) return false;

        NV_ENC_OPEN_ENCODE_SESSION_EX_PARAMS Session{};
        Session.version=NV_ENC_OPEN_ENCODE_SESSION_EX_PARAMS_VER;
        Session.deviceType=NV_ENC_DEVICE_TYPE_DIRECTX;
        Session.device=Dev;Session.apiVersion=NVENCAPI_VERSION;
        if (!Check(API.nvEncOpenEncodeSessionEx(&Session,&Encoder),TEXT("session"))) return false;
        NV_ENC_PRESET_CONFIG Base{};
        Base.version=NV_ENC_PRESET_CONFIG_VER;
        Base.presetCfg.version=NV_ENC_CONFIG_VER;
        constexpr NV_ENC_TUNING_INFO Tuning=NV_ENC_TUNING_INFO_LOW_LATENCY;
        if (!Check(API.nvEncGetEncodePresetConfigEx(Encoder,NV_ENC_CODEC_HEVC_GUID,NV_ENC_PRESET_P2_GUID,Tuning,&Base),TEXT("preset"))) return false;
        NV_ENC_CONFIG& Codec=Base.presetCfg;
        Codec.profileGUID=bTenBit?NV_ENC_HEVC_PROFILE_MAIN10_GUID:NV_ENC_HEVC_PROFILE_MAIN_GUID;
        Codec.gopLength=1;Codec.frameIntervalP=1;
        Codec.frameFieldMode=NV_ENC_PARAMS_FRAME_FIELD_MODE_FRAME;
        Codec.rcParams.rateControlMode=NV_ENC_PARAMS_RC_CONSTQP;
        Codec.rcParams.constQP.qpIntra=10;Codec.rcParams.constQP.qpInterP=10;Codec.rcParams.constQP.qpInterB=10;
        Codec.rcParams.enableLookahead=0;Codec.rcParams.lookaheadDepth=0;Codec.rcParams.zeroReorderDelay=1;
        Codec.rcParams.multiPass=NV_ENC_MULTI_PASS_DISABLED;
        Codec.rcParams.enableAQ=0;Codec.rcParams.enableTemporalAQ=0;
        auto& H=Codec.encodeCodecConfig.hevcConfig;
        H.chromaFormatIDC=1;H.pixelBitDepthMinus8=bTenBit?2:0;H.idrPeriod=1;
        H.repeatSPSPPS=1;H.outputAUD=1;
        auto& V=H.hevcVUIParameters;
        V.videoSignalTypePresentFlag=1;V.colourDescriptionPresentFlag=1;V.videoFullRangeFlag=0;
        V.colourPrimaries=NV_ENC_VUI_COLOR_PRIMARIES_BT709;
        V.transferCharacteristics=NV_ENC_VUI_TRANSFER_CHARACTERISTIC_BT709;
        // NVENC packed RGB input uses the SD luma weights. Preserve that
        // label here, then convert the encoded YUV to Rec.709 at edit time.
        V.colourMatrix=NV_ENC_VUI_MATRIX_COEFFS_SMPTE170M;
        NV_ENC_INITIALIZE_PARAMS Options{};
        Options.version=NV_ENC_INITIALIZE_PARAMS_VER;
        Options.encodeGUID=NV_ENC_CODEC_HEVC_GUID;Options.presetGUID=NV_ENC_PRESET_P2_GUID;
        Options.encodeWidth=Options.darWidth=Options.maxEncodeWidth=WH.X;
        Options.encodeHeight=Options.darHeight=Options.maxEncodeHeight=WH.Y;
        Options.frameRateNum=30;Options.frameRateDen=1;Options.enablePTD=1;
        Options.bufferFormat=Fmt;
        Options.enableEncodeAsync=0;Options.encodeConfig=&Codec;Options.tuningInfo=Tuning;
        if (!Check(API.nvEncInitializeEncoder(Encoder,&Options),TEXT("initialize"))) return false;
        if (FAILED(Dev->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&InFence))) ||
            FAILED(Dev->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&OutFence)))) return false;
        D3D12_HEAP_PROPERTIES Heap{};Heap.Type=D3D12_HEAP_TYPE_READBACK;Heap.CreationNodeMask=1;Heap.VisibleNodeMask=1;
        D3D12_RESOURCE_DESC Desc{};
        Desc.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;
        Desc.Width=uint64(WH.X)*WH.Y*4;Desc.Height=1;Desc.DepthOrArraySize=1;
        Desc.MipLevels=1;Desc.SampleDesc.Count=1;Desc.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
        if (FAILED(Dev->CreateCommittedResource(&Heap,D3D12_HEAP_FLAG_NONE,&Desc,D3D12_RESOURCE_STATE_COPY_DEST,nullptr,IID_PPV_ARGS(&Readback)))) return false;
        if (!Register(Readback,(uint32)Desc.Width,1,true,OutReg)) return false;
        bStarted=true;
        UE_LOG(LogTemp,Display,TEXT("SC Native RGB encoding=1 LiveDX D3D12 GPU surfaces %d x %d HEVC %d-bit"),WH.X,WH.Y,bTenBit?10:8);
        return true;
    }
    bool Offer(void* Device,void* Texture,FIntPoint Size,int32 Number)
    {
        if (!Texture || !Output || bFinished || Number!=Count) return false;
        if (!bStarted)
        {
            auto* Native=static_cast<ID3D12Resource*>(Texture);
            const auto Desc=Native->GetDesc();
            UE_LOG(LogTemp,Display,TEXT("SC LiveDX native DXGI format=%d dimension=%d flags=%d %lld x %d"),int(Desc.Format),int(Desc.Dimension),int(Desc.Flags),(long long)Desc.Width,Desc.Height);
            bTenBit=Desc.Format==DXGI_FORMAT_R10G10B10A2_UNORM;
            if (!bTenBit && Desc.Format!=DXGI_FORMAT_B8G8R8A8_UNORM) return false;
            Fmt=bTenBit ? NV_ENC_BUFFER_FORMAT_ABGR10:NV_ENC_BUFFER_FORMAT_ARGB;
            if (!Init(static_cast<ID3D12Device*>(Device),Size)) return false;
        }
        NV_ENC_REGISTERED_PTR& Ref=Inputs.FindOrAdd(Texture);
        if (!Ref && !Register(Texture,Size.X,Size.Y,false,Ref)) return false;
        NV_ENC_MAP_INPUT_RESOURCE Src{},Dst{};
        Src.version=Dst.version=NV_ENC_MAP_INPUT_RESOURCE_VER;
        Src.registeredResource=Ref;Dst.registeredResource=OutReg;
        if (!Check(API.nvEncMapInputResource(Encoder,&Src),TEXT("map color"))) return false;
        if (!Check(API.nvEncMapInputResource(Encoder,&Dst),TEXT("map stream")))
        {
            API.nvEncUnmapInputResource(Encoder,Src.mappedResource);
            return false;
        }
        bool Good=false;
        NV_ENC_INPUT_RESOURCE_D3D12 Image{};Image.version=NV_ENC_INPUT_RESOURCE_D3D12_VER;
        Image.pInputBuffer=Src.mappedResource;
        Image.inputFencePoint.version=NV_ENC_FENCE_POINT_D3D12_VER;
        Image.inputFencePoint.pFence=InFence;Image.inputFencePoint.bWait=1;Image.inputFencePoint.waitValue=Count+1;
        NV_ENC_OUTPUT_RESOURCE_D3D12 Bits{};Bits.version=NV_ENC_OUTPUT_RESOURCE_D3D12_VER;
        Bits.pOutputBuffer=Dst.mappedResource;
        Bits.outputFencePoint.version=NV_ENC_FENCE_POINT_D3D12_VER;
        Bits.outputFencePoint.pFence=OutFence;Bits.outputFencePoint.bSignal=1;Bits.outputFencePoint.signalValue=Count+1;
        NV_ENC_PIC_PARAMS P{};P.version=NV_ENC_PIC_PARAMS_VER;
        P.pictureStruct=NV_ENC_PIC_STRUCT_FRAME;P.frameIdx=Count;P.inputTimeStamp=Count;P.inputDuration=1;
        P.inputWidth=Size.X;P.inputHeight=Size.Y;P.inputPitch=Size.X;P.bufferFmt=Src.mappedBufferFmt;
        P.inputBuffer=&Image;P.outputBitstream=&Bits;
        P.encodePicFlags=NV_ENC_PIC_FLAG_FORCEIDR|NV_ENC_PIC_FLAG_OUTPUT_SPSPPS;
        // GPU copy already finished on the engine fence. The NVENC fence and
        // lock make the output safe before reusing the same small bitstream.
        if (SUCCEEDED(InFence->Signal(Count+1)) && Check(API.nvEncEncodePicture(Encoder,&P),TEXT("submit")))
        {
            NV_ENC_LOCK_BITSTREAM Buffer{};Buffer.version=NV_ENC_LOCK_BITSTREAM_VER;
            Buffer.outputBitstream=&Bits;Buffer.doNotWait=0;
            if (Check(API.nvEncLockBitstream(Encoder,&Buffer),TEXT("wait bitstream")))
            {
                Good=Buffer.bitstreamBufferPtr && Buffer.bitstreamSizeInBytes>0 && Buffer.outputTimeStamp==uint64(Count)
                    && Output->Write(static_cast<uint8*>(Buffer.bitstreamBufferPtr),Buffer.bitstreamSizeInBytes);
                Good=Check(API.nvEncUnlockBitstream(Encoder,&Bits),TEXT("release bitstream")) && Good;
            }
        }
        API.nvEncUnmapInputResource(Encoder,Dst.mappedResource);
        API.nvEncUnmapInputResource(Encoder,Src.mappedResource);
        if (Good) ++Count;
        return Good;
    }
    void Release()
    {
        if (Encoder)
        {
            for (auto& Entry:Inputs) if (Entry.Value) API.nvEncUnregisterResource(Encoder,Entry.Value);
            if (OutReg) API.nvEncUnregisterResource(Encoder,OutReg);
            API.nvEncDestroyEncoder(Encoder);Encoder=nullptr;
        }
        if (InFence) {InFence->Release();InFence=nullptr;}
        if (OutFence) {OutFence->Release();OutFence=nullptr;}
        if (Readback) {Readback->Release();Readback=nullptr;}
        if (Dll) {FPlatformProcess::FreeDllHandle(Dll);Dll=nullptr;}
        Output.Reset();
    }
    ~FState(){Release();}
#endif
};
FSCLiveDX::FSCLiveDX():Impl(MakeUnique<FState>()){}
FSCLiveDX::~FSCLiveDX()=default;
bool FSCLiveDX::Start(const FString& Prefix,const FString& Mux)
{
    Impl->Prefix=Prefix;Impl->Mux=Mux;
    Impl->Output.Reset(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Prefix+TEXT("_gpu.h265")),false,true));
    return Impl->Output.IsValid();
}
bool FSCLiveDX::Submit(void* Device,void* Texture,FIntPoint Size,int32 Number)
{
#if PLATFORM_WINDOWS
    return Impl->Offer(Device,Texture,Size,Number);
#else
    return false;
#endif
}
bool FSCLiveDX::Finish()
{
#if PLATFORM_WINDOWS
    if (Impl->bFinished) return false;
    Impl->bFinished=true;
    Impl->Release();
    if (Impl->Count<1) return false;
    // Lossless remux of access units only. Wall timestamps stay in _video.csv.
    const FString Source=Impl->Prefix+TEXT("_gpu.h265");
    const FString Args=FString::Printf(TEXT("-v error -nostdin -y -fflags +genpts -r 30 -f hevc -i \"%s\" -map 0:v:0 -c copy -color_range tv -colorspace smpte170m -color_primaries bt709 -color_trc bt709 -tag:v hvc1 \"%s_capture.mp4\""),*Source,*Impl->Prefix);
    FProcHandle Process=FPlatformProcess::CreateProc(*Impl->Mux,*Args,false,true,true,nullptr,0,nullptr,nullptr);
    if (!Process.IsValid()) return false;
    FPlatformProcess::WaitForProc(Process);int32 Result=-1;
    FPlatformProcess::GetProcReturnCode(Process,&Result);FPlatformProcess::CloseProc(Process);
    UE_LOG(LogTemp,Display,TEXT("SC LiveDX mux frames=%d result=%d"),Impl->Count,Result);
    return Result==0;
#else
    return false;
#endif
}
