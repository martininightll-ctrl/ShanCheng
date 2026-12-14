#include "SCImport.h"
#include "Engine/Texture2D.h"
#include "ImageCore.h"
#include "IImageWrapperModule.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Materials/MaterialExpression.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionCollectionParameter.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionTextureObjectParameter.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionPerInstanceCustomData.h"
#include "Materials/MaterialExpressionVertexInterpolator.h"
#include "Materials/MaterialExpressionTextureSampleParameter2D.h"
#include "Materials/MaterialExpressionTime.h"
#include "Materials/MaterialExpressionVertexColor.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialExpressionTransform.h"
#include "Materials/MaterialExpressionCameraPositionWS.h"
#include "Materials/MaterialExpressionPixelNormalWS.h"
#include "Materials/MaterialExpressionParticleColor.h"
#include "Materials/MaterialExpressionParticleRelativeTime.h"
#include "Materials/MaterialExpressionDepthFade.h"
#include "Materials/MaterialParameterCollection.h"
#include "Serialization/JsonWriter.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/Crc.h"
#include "HAL/FileManager.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Modules/ModuleManager.h"

namespace SCBuild {
UTexture2D* FSite::GetTexture(const FString& Path,int32 Mode,bool Flip,bool IsUI)
{
    if (Path.IsEmpty()) return nullptr;
    const FString Key=Path+FString::Printf(TEXT(":%d%d%d"),Mode,Flip,IsUI);
    if (auto* Found=Textures.Find(Key)) return *Found;
    const FString File=Root/Path;
    FString Pretty=FPaths::GetBaseFilename(File);
    if (Pretty.Len()>40) Pretty=Pretty.Left(40);
    for (auto& C:Pretty) if (!FChar::IsAlnum(C)) C=TCHAR('_');
    const FString Package=FString::Printf(TEXT("/Game/ShanCheng/Textures/T_%s_%08X"),*Pretty,FCrc::StrCrc32(*Key));
    // Two scanned fabrics have a 4096-pixel width but non-block-aligned
    // heights (4099 and 4181). UE otherwise stores three complete uncompressed
    // colour/normal/ARM pyramids for each, costing almost half a GiB.
    // Use UE's cook-time filter and keep the full original source for reimport.
    const bool BaySheet=Path.EndsWith(TEXT("OccupiedBays.png"));
    // The pilot and the V01 can be over 100 m apart. Keep only the common
    // apartment/HQ parquet maps ready across a hard camera cut. Preserve the
    // mip pyramid and anisotropic filtering, including for the distant floor.
    const bool RelayFloor=Path.Contains(TEXT("/herringbone_parquet/"));
    const bool Resident=IsUI || Mode==3 || BaySheet || RelayFloor;
    const bool Textile=Path.Contains(TEXT("/cotton_jersey/")) || Path.Contains(TEXT("/poly_wool_herringbone/"));
    if (!ForceImages && FPaths::FileExists(Filename(Package)) &&
        IFileManager::Get().GetTimeStamp(*Filename(Package)) >= IFileManager::Get().GetTimeStamp(*File))
    {
        if (auto* ExistingTex=Existing<UTexture2D>(Package))
        {
            if ((bool(ExistingTex->NeverStream)==Resident) && (!Textile || (ExistingTex->PowerOfTwoMode==ETexturePowerOfTwoSetting::ResizeToSpecificResolution &&
                ExistingTex->ResizeDuringBuildX==4096 && ExistingTex->ResizeDuringBuildY==4096)))
            {
                Textures.Add(Key,ExistingTex);
                return ExistingTex;
            }
        }
    }
    IImageWrapperModule& Wrapper=FModuleManager::LoadModuleChecked<IImageWrapperModule>("ImageWrapper");
    TArray<uint8> Bytes;
    FImage Image;
    if (!FFileHelper::LoadFileToArray(Bytes,*File) || !Wrapper.DecompressImage(Bytes.GetData(),Bytes.Num(),Image))
    {
        UE_LOG(LogSCImport,Error,TEXT("Cannot decode %s"),*Path);
        return nullptr;
    }
    Bytes.Empty();
    if (Image.Format!=ERawImageFormat::BGRA8) Image.ChangeFormat(ERawImageFormat::BGRA8,Image.GammaSpace);
    Image.GammaSpace=Mode==0 ? EGammaSpace::sRGB : EGammaSpace::Linear;
    auto* Tex=MakeAsset<UTexture2D>(Package);
    Tex->Source.Init(Image);
    Tex->SRGB=(Mode==0);
    Tex->CompressionSettings=Mode==1 ? TC_Normalmap : Mode==2 ? TC_Masks : Mode==3 ? TC_VectorDisplacementmap : IsUI ? TC_EditorIcon : TC_Default;
    if (Textile)
    {
        Tex->PowerOfTwoMode=ETexturePowerOfTwoSetting::ResizeToSpecificResolution;
        Tex->ResizeDuringBuildX=4096;Tex->ResizeDuringBuildY=4096;
        UE_LOG(LogSCImport,Display,TEXT("SC 4K fabric cook enabled for %s"),*Path);
    }
    Tex->bFlipGreenChannel=Flip;
    Tex->LODGroup=IsUI ? TEXTUREGROUP_UI : Mode==1 ? TEXTUREGROUP_WorldNormalMap : TEXTUREGROUP_World;
    Tex->MipGenSettings=IsUI ? TMGS_NoMipmaps : (Mode==0 ? TMGS_Sharpen2 : TMGS_SimpleAverage);
    Tex->NeverStream=Resident;
    if (RelayFloor) UE_LOG(LogSCImport,Display,TEXT("SC relay floor resident with mips %s"),*Path);
    if (BaySheet) Tex->CompressionSettings=TC_BC7;
    if (Mode==3)
    {
        Tex->MipGenSettings=TMGS_NoMipmaps;
        Tex->Filter=TF_Nearest;
        Tex->AddressX=TA_Clamp; Tex->AddressY=TA_Clamp;
        Tex->CompressionNoAlpha=true;
    }
    Tex->VirtualTextureStreaming=false;
    Tex->PostEditChange();
    if (!SaveAsset(Tex)) return nullptr;
    UE_LOG(LogSCImport,Display,TEXT("SC Texture %dx%d %s"),Image.SizeX,Image.SizeY,*Path);
    Textures.Add(Key,Tex);
    if (Textures.Num()%4==0) FlushBuild();
    return Tex;
}

bool FSite::InitCollection()
{
    const FString Package=TEXT("/Game/ShanCheng/Materials/MPC_Basin");
    Weather=Existing<UMaterialParameterCollection>(Package);
    if (Weather) return true;
    Weather=MakeAsset<UMaterialParameterCollection>(Package);
    auto Define=[this](const TCHAR* Key,float Default)
    {
        FCollectionScalarParameter Data;
        Data.ParameterName=Key;
        Data.DefaultValue=Default;
        Weather->ScalarParameters.Add(Data);
    };
    Define(TEXT("Wetness"),.56f);
    Define(TEXT("Night"),1.f);
    Define(TEXT("Wind"),.4f);
    Define(TEXT("Rain"),0.f);
    Weather->PostEditChange();
    return SaveAsset(Weather);
}
using FNode=UMaterialExpression;
struct FPort
{
    const TCHAR* Name;
    FNode* Source;
    int32 Pin=0;
};
struct FGraph
{
    UMaterial* Mat;
    UMaterialParameterCollection* Parameters;
    int32 Y=-850;
    int32 LinkCount=0;
    template<typename T> T* New(int32 X=-1400,int32 At=INDEX_NONE)
    {
        auto* Node=NewObject<T>(Mat,NAME_None,RF_Transactional);
        Mat->GetExpressionCollection().AddExpression(Node);
        Node->Material=Mat;
        Node->MaterialExpressionEditorX=X;
        Node->MaterialExpressionEditorY=At==INDEX_NONE ? Y : At;
        if (At==INDEX_NONE) Y+=175;
        Node->UpdateMaterialExpressionGuid(true,false);
        return Node;
    }
    UMaterialExpressionScalarParameter* Scalar(const TCHAR* Name,float Default)
    {
        auto* Node=New<UMaterialExpressionScalarParameter>();
        Node->ParameterName=Name;
        Node->DefaultValue=Default;
        Node->UpdateParameterGuid(true,false);
        return Node;
    }
    FNode* Collection(const TCHAR* Name)
    {
        auto* Node=New<UMaterialExpressionCollectionParameter>();
        Node->Collection=Parameters;
        Node->ParameterName=Name;
        Node->ParameterId=Parameters->GetParameterId(Name);
        return Node;
    }
    UMaterialExpressionTextureSampleParameter2D* Texture(UTexture2D* T,const TCHAR* Name,EMaterialSamplerType Type,FNode* UV,int32 Row)
    {
        if (!T) return nullptr;
        auto* Node=New<UMaterialExpressionTextureSampleParameter2D>(-970,Row);
        Node->Texture=T;
        Node->ParameterName=Name;
        Node->SamplerType=Type;
        Node->UpdateParameterGuid(true,false);
        if (UV) Node->Coordinates.Connect(0,UV);
        return Node;
    }
    UMaterialExpressionCustom* Formula(const TCHAR* Title,ECustomMaterialOutputType Type,const FString& Code,std::initializer_list<FPort> Sources,int32 X=-470,int32 At=INDEX_NONE)
    {
        auto* Node=New<UMaterialExpressionCustom>(X,At==INDEX_NONE ? -650+LinkCount++*285 : At);
        Node->Description=Title;
        Node->Code=Code;
        Node->OutputType=Type;
        Node->Inputs.Reset();
        for (const auto& Port:Sources)
        {
            if (!Port.Source) continue;
            FCustomInput& Input=Node->Inputs.AddDefaulted_GetRef();
            Input.InputName=Port.Name;
            Input.Input.Connect(Port.Pin,Port.Source);
        }
        return Node;
    }
    void Link(EMaterialProperty Property,FNode* From,int32 Which=0)
    {
        if (FExpressionInput* Pin=Mat->GetExpressionInputForProperty(Property)) Pin->Connect(Which,From);
    }
};

UMaterial* FSite::GetMaster(const FObj& Opt,UTexture2D* C,UTexture2D* N,UTexture2D* A)
{
    const FString Kind=Str(Opt,TEXT("kind"),TEXT("surface"));
    const bool Two=Flag(Opt,TEXT("two"));
    const bool Mask=Flag(Opt,TEXT("mask")) || Kind==TEXT("sign");
    const bool Particle=Kind==TEXT("mist") || Kind==TEXT("spray") || Kind==TEXT("rain");
    const bool Light=Kind==TEXT("light") || Particle;
    const bool Terrain=Kind==TEXT("terrain");
    const bool Skin=Kind==TEXT("skin"),Eyes=Kind==TEXT("eye"),Woven=Kind==TEXT("woven"),Locks=Kind==TEXT("fibre");
    const bool Inner=Kind==TEXT("lining");
    const bool Drawing=Kind==TEXT("illustration");
    const bool Machine=Kind==TEXT("vanso");
    const bool Human=Inner || Drawing || Machine || Kind==TEXT("silkfin") || Kind==TEXT("person") || Skin || Eyes || Woven || Locks;
    const bool Water=Kind==TEXT("river");
    const bool Leaf=Kind==TEXT("leaves");
    const bool Fall=Kind==TEXT("fall");
    const bool CarCoat=Kind==TEXT("coupe");
    const bool Commuter=Kind==TEXT("car");
    const bool Shell=Woven && Str(Opt,TEXT("clothProfile"))==TEXT("shell");
    const bool Blade=Kind==TEXT("blade"), Screen=Kind==TEXT("windshield"), Quarter=Kind==TEXT("quarterlight");
    const bool Glazing=Kind==TEXT("vitrine") || Quarter || Screen;
    const bool Bays=Kind==TEXT("offices") || Kind==TEXT("occupied");
    const bool Towers=Kind==TEXT("towers") || Kind==TEXT("district") || Kind==TEXT("lightwall");
    const bool Road=Kind==TEXT("road");
    const bool Ground=Road || Kind==TEXT("paving");
    const bool Oil=Kind==TEXT("simmer"), Beef=Kind==TEXT("marbled");
    FString Key=FString::Printf(TEXT("%s_%d%d%d%d%d"),*Kind,Two,Mask,C!=nullptr,N!=nullptr,A!=nullptr);
    if (Terrain) Key+=TEXT("_Bank03");
    if (Oil) Key+=TEXT("_Convection01");
    if (Woven && !Str(Opt,TEXT("clothProfile")).IsEmpty()) Key+=TEXT("_")+Str(Opt,TEXT("clothProfile"));
    if (UMaterial* Found=Masters.FindRef(Key)) return Found;
    const FString Package=TEXT("/Game/ShanCheng/Materials/M_")+Key;
    if (!ForceMats)
    {
        if (auto* Old=Existing<UMaterial>(Package))
        {
            Masters.Add(Key,Old);
            return Old;
        }
    }
    UMaterial* M=MakeAsset<UMaterial>(Package);
    M->PreEditChange(nullptr);
    M->TwoSided=Two || Particle;
    const bool Plume=Kind==TEXT("pulsejet");
    M->BlendMode=Plume ? BLEND_Additive : (Particle || Fall || Glazing) ? BLEND_Translucent : Mask ? BLEND_Masked : BLEND_Opaque;
    if (Fall) M->TranslucencyLightingMode=TLM_Surface;
    if (Glazing)
    {
        M->TranslucencyLightingMode=TLM_SurfacePerPixelLighting;
        M->bScreenSpaceReflections=true;
    }
    M->OpacityMaskClipValue=.36f;
    M->SetShadingModel((CarCoat || Commuter) ? MSM_ClearCoat : (Light || Plume) ? MSM_Unlit : Skin ? MSM_SubsurfaceProfile : Leaf ? MSM_TwoSidedFoliage : MSM_DefaultLit);
    M->SetUsageByFlag(MATUSAGE_InstancedStaticMeshes,!(Terrain || Particle));
    M->SetUsageByFlag(MATUSAGE_Nanite,!(Terrain || Particle || Human || Fall || Glazing || Plume || Kind==TEXT("pedestrian")));
    M->SetUsageByFlag(MATUSAGE_SkeletalMesh,Human);
    M->SetUsageByFlag(MATUSAGE_MorphTargets,Human);
    M->SetUsageByFlag(MATUSAGE_NiagaraSprites,Particle);
    FGraph G{M,Weather};
    auto* UV=G.New<UMaterialExpressionTextureCoordinate>();
    FNode* T=G.New<UMaterialExpressionTime>();
    if (Kind==TEXT("silkfin"))
        G.Link(MP_WorldPositionOffset,G.Formula(TEXT("Wind in silk"),CMOT_Float3,TEXT("float u=saturate(SCUV.y);float s=3.12*SCT+SCUV.x*2.16+u*4.; return float3(3.18*sin(s),1.71*cos(s*.76),1.84*cos(s))*u*u;"),{{TEXT("SCUV"),UV},{TEXT("SCT"),T}}));
    FNode* P=G.New<UMaterialExpressionWorldPosition>();
    FNode* V=Particle ? (FNode*)G.New<UMaterialExpressionParticleColor>() : (FNode*)G.New<UMaterialExpressionVertexColor>();
    FNode* Night=G.Collection(TEXT("Night"));
    FNode* Wet=G.Collection(TEXT("Wetness"));
    FNode* LightGain=G.Scalar(TEXT("Glow"),0.f);
    FNode* TintGain=G.Scalar(TEXT("Gain"),1.f);
    FNode* Metal=G.Scalar(TEXT("Metal"),0.f);
    FNode* Rough=G.Scalar(TEXT("Rough"),.66f);
    if (Kind==TEXT("pedestrian"))
    {
        // 16 samples per motion clip, four clips per outfit. No dependency
        // on the temporal phase of the camera. Use vertical interpolation
        // between frames at the exact centre of the current vertex column.
        auto* MotionTexture=G.New<UMaterialExpressionTextureObjectParameter>();
        MotionTexture->ParameterName=TEXT("OcclusionRoughMetal");
        MotionTexture->Texture=A;
        MotionTexture->SamplerType=SAMPLERTYPE_LinearColor;
        MotionTexture->UpdateParameterGuid(true,false);
        auto* Times=G.New<UMaterialExpressionPerInstanceCustomData3Vector>();
        Times->DataIndex=0;
        Times->ConstDefaultValue=FLinearColor(0.f,0.f,0.f,0.f);
        auto* Dye=G.New<UMaterialExpressionPerInstanceCustomData3Vector>();
        Dye->DataIndex=3;Dye->ConstDefaultValue=FLinearColor::White;
        auto* Fabric=G.New<UMaterialExpressionVertexInterpolator>();
        Fabric->Input.Connect(0,Dye);
        auto* Shift=G.Formula(TEXT("Analytic frame blend on the motion atlas"),CMOT_Float3,
            TEXT("float2 phase=frac(SCTimes.xy)*16.; float2 phi=floor(phase);")
            TEXT("float shift=step(1.5,SCTimes.z)*32.;float amount=saturate(SCTimes.z-shift*.0625);")
            TEXT("float2 k=phi+float2(.5,16.5)+shift; float2 l=k+1.-step(14.5,phi)*16.;")
            TEXT("float3 w=Texture2DSampleLevel(SCAtlas,SCAtlasSampler,float2(SCUV.x,k.x/64.),0).rgb;")
            TEXT("float3 n=Texture2DSampleLevel(SCAtlas,SCAtlasSampler,float2(SCUV.x,l.x/64.),0).rgb;")
            TEXT("float3 a=Texture2DSampleLevel(SCAtlas,SCAtlasSampler,float2(SCUV.x,k.y/64.),0).rgb;")
            TEXT("float3 b=Texture2DSampleLevel(SCAtlas,SCAtlasSampler,float2(SCUV.x,l.y/64.),0).rgb;")
            TEXT("return (lerp(lerp(a,b,frac(phase.y)),lerp(w,n,frac(phase.x)),amount)*255.-128.)*.8;"),
            {{TEXT("SCUV"),UV},{TEXT("SCTimes"),Times},{TEXT("SCAtlas"),MotionTexture}});
        auto* Local=G.New<UMaterialExpressionTransform>();
        Local->TransformSourceType=TRANSFORMSOURCE_Instance;Local->TransformType=TRANSFORM_World;
        Local->Input.Connect(0,Shift);
        G.Link(MP_WorldPositionOffset,Local);
        auto* FabricTint=G.Formula(TEXT("Far garment colours"),CMOT_Float3,
            TEXT("float3 cloth=lerp(float3(1.,1.,1.),max(SCDye,.008),saturate(SCA));return saturate(pow(saturate(SCV),2.2)*cloth);"),
            {{TEXT("SCV"),V},{TEXT("SCA"),V,4},{TEXT("SCDye"),Fabric}});
        G.Link(MP_BaseColor,FabricTint);
        G.Link(MP_Roughness,Rough);
        G.Link(MP_Metallic,Metal);
    }
    else if (Plume)
    {
        auto* Stream=G.Formula(TEXT("V01 electric jet"),CMOT_Float3,
            TEXT("float v=saturate(SCUV.y);float u=frac(SCUV.x);float b=floor(SCUV.x*.5);float t=SCT*26.;")
            TEXT("float e=sin(18.84956*u+v*13.-2.61*t)+.46*sin(31.41593*u-v*9.+1.37*t);")
            TEXT("float f=saturate(.832+.142*e+.031*cos(v*112.-1.5*t));")
            TEXT("float tip=saturate(1.-v+.073*e);float rings=.64+.36*cos(v*48.-t*1.19);")
            TEXT("float3 low=float3(.044,.413,1.);float3 high=float3(.32,1.,.959);")
            TEXT("float3 c=lerp(high,low,saturate(1.74*v));float shade=lerp(3.0,1.0,SCNight);")
            TEXT("if(b<.5) return shade*lerp(float3(.94,1.,1.),high,saturate(4.*v))*(10.17+4.7*rings)*f*pow(saturate(1.-1.82*v),1.13);")
            TEXT("if(b<1.5)return shade*c*(1.15+2.04*rings)*pow(tip,1.94)*f;")
            TEXT("return shade*float3(.054,.45,.8)*.273*tip*tip*f;"),
            {{TEXT("SCUV"),UV},{TEXT("SCT"),T},{TEXT("SCNight"),Night}});
        G.Link(MP_EmissiveColor,Stream);
        G.Link(MP_Opacity,G.Scalar(TEXT("ThrustGain"),.891f));
    }
    else if (Particle)
    {
        FString Scatter;
        if (Kind==TEXT("rain"))
            Scatter=TEXT("float d=sin(SCP.x*.016+SCP.z*.0047)*sin(SCP.y*.011+SCP.x*.008);float a=1.+.71*d;")
                    TEXT("return max(SCV,0)*SCGlow*a*lerp(4.2,.81,SCNight);");
        else if (Kind==TEXT("mist"))
            Scatter=TEXT("float lifting=1.165-.27*SCUV.y;return max(SCV,0)*SCGlow*lifting*lerp(4.6,1.39,SCNight);");
        else Scatter=TEXT("return max(SCV,0)*SCGlow*lerp(4.,1.,SCNight);");
        auto* COut=G.Formula(TEXT("Luminous mist"),CMOT_Float3,Scatter,{{TEXT("SCV"),V},{TEXT("SCGlow"),LightGain},{TEXT("SCP"),P},{TEXT("SCUV"),UV},{TEXT("SCNight"),Night}});
        G.Link(MP_EmissiveColor,COut);
        const bool Cloud=Kind==TEXT("mist");
        auto* Life=G.New<UMaterialExpressionParticleRelativeTime>();
        FNode* ParticleEye=G.New<UMaterialExpressionCameraPositionWS>();
        FString Code=TEXT("float2 q=SCUV-.5;float life=saturate(SCLife);");
        if (Kind==TEXT("rain"))
        {
            Code+=TEXT("float d=length(SCP-SCEye);float edge=saturate(1.-2.*abs(q.y));return SCA*smoothstep(136.,433.,d)*exp(-q.x*q.x*26.-q.y*q.y*2.95)*sqrt(edge)*(.47+.53*smoothstep(.0,.046,life))*(1.-smoothstep(.77,1.,life));");
        }
        else if (Cloud)
        {
            // Particle space, sheared by the large eddy. The second octave is carried with the first.
            Code+=TEXT("float2 e=SCUV*4.41+float2(.37*SCT-3.1*life,4.37*life+.17*SCT);float density=0.;")
                  TEXT("[unroll]for (int i=0;i<3;i++){float2 j=floor(e);float2 f=frac(e);f=f*f*(3.-2.*f);")
                  TEXT("float4 h=frac(float4(j.x,j.x+1.,j.x,j.x+1.)*.1031+float4(j.y,j.y,j.y+1.,j.y+1.)*.1583);")
                  TEXT("h*=h+27.19;h=frac(h*(h+11.79));float a=lerp(lerp(h.x,h.y,f.x),lerp(h.z,h.w,f.x),f.y)-.5;")
                  TEXT("density+=a*(i==0?.67:i==1?.329:.17);e=float2(1.73*e.x+1.35*e.y,-1.35*e.x+1.73*e.y)+a*.79;}")
                  TEXT("float r=dot(q,q)*4.;float body=saturate(1.-r);")
                  TEXT("float plume=saturate(body*.71+density*2.21)*body;")
                  TEXT("return saturate(SCA*plume*(.49+.51*smoothstep(.0,.097,life))*(1.-smoothstep(.31,.98,life))*1.79);");
        }
        else
        {
            Code+=TEXT("float s=1.-smoothstep(.13,.25,dot(q,q));return saturate(SCA*s*(1.-smoothstep(.53,1.,life))*(1.18-.86*q.y));");
        }
        FNode* Alpha=G.Formula(TEXT("Particle dispersion"),CMOT_Float1,Code,
            {{TEXT("SCUV"),UV},{TEXT("SCT"),T},{TEXT("SCA"),V,4},{TEXT("SCLife"),Life},{TEXT("SCP"),P},{TEXT("SCEye"),ParticleEye}});
        if (Cloud)
        {
            auto* Fade=G.New<UMaterialExpressionDepthFade>();
            Fade->FadeDistanceDefault=14.f;
            Fade->InOpacity.Connect(0,Alpha);
            Alpha=Fade;
        }
        G.Link(MP_Opacity,Alpha);
    }
    else if (Blade || Screen || Quarter)
    {
        const FString Sweep=
            TEXT("float active=smoothstep(.069,.5,SCRain)*SCMotor;")
            TEXT("float cursor=frac(SCT*.663);float phase=saturate(cursor*1.16);")
            TEXT("float wave=active*(.5-.5*cos(6.2831853*phase));");
        auto* Motor=G.Scalar(TEXT("Wipe"),0.f);
        auto* Storm=G.Collection(TEXT("Rain"));
        if (Blade)
        {
            const FString Shift=Sweep+
                TEXT("float j=step(.5,SCA);float2 p=lerp(float2(.897,-.437),float2(.963,.037),j);")
                TEXT("float f=wave*lerp(1.485,1.417,j);float a=sin(f);float b=cos(f);")
                TEXT("float2 delta=SCUV-p;float2 q=p+float2(delta.x*b-delta.y*a,delta.x*a+delta.y*b);")
                TEXT("float2 x=float2(q.x,SCUV.x);float2 y=float2(q.y,SCUV.y);")
                TEXT("float2 z=1.202-.137*x-.469*x*x-.161*y*y-.136*y*y*y*y-.062*x*y*y+.205*x*x*x;")
                TEXT("return float3(q-SCUV,z.x-z.y)*100.;");
            auto* Off=G.Formula(TEXT("Twin rain blades"),CMOT_Float3,Shift,
                {{TEXT("SCUV"),UV},{TEXT("SCT"),T},{TEXT("SCRain"),Storm},{TEXT("SCA"),V,4},{TEXT("SCMotor"),Motor}});
            auto* Transform=G.New<UMaterialExpressionTransform>(-293,-723);
            Transform->TransformSourceType=TRANSFORMSOURCE_Local;
            Transform->TransformType=TRANSFORM_World;
            Transform->Input.Connect(0,Off);
            G.Link(MP_WorldPositionOffset,Transform);
            G.Link(MP_BaseColor,G.Formula(TEXT("Weathered rubber"),CMOT_Float3,TEXT("return pow(SCV,2.2);"),{{TEXT("SCV"),V}}));
            G.Link(MP_Metallic,Metal);G.Link(MP_Roughness,Rough);
        }
        else
        {
            auto* Beads=GetTexture(TEXT("Assets/Derived/WaxBeads.png"),2);
            if (!Beads) return nullptr;
            auto* InputUV=G.Formula(TEXT("Sloped glass"),CMOT_Float2,
                Screen ? TEXT("return SCUV*float2(2.612,2.396);") : TEXT("return SCUV*float2(26.381,23.616);"),{{TEXT("SCUV"),UV}},-1430,372);
            auto* Cap=G.Texture(Beads,TEXT("WaterFilm"),SAMPLERTYPE_Masks,InputUV,461);
            FString W=TEXT("float t=saturate(.437*SCWet+.79*SCRain);");
            if (Screen)
            {
                W+=Sweep+TEXT("float clearMask=0.;")
                   TEXT("[unroll]for(int i=0;i<2;i++){float2 p=SCUV-lerp(float2(.897,-.437),float2(.963,.037),float(i));")
                   TEXT("float h=length(p);float a=atan2(-p.x,p.y)-lerp(.057,.236,float(i));")
                   TEXT("float f=a/lerp(1.485,1.417,float(i));float edge=lerp(.568,.517,float(i))-h;")
                   TEXT("float wiped=smoothstep(.0,.011,min(min(edge,h-.099),min(f,1.-f)));")
                   TEXT("float up=acos(clamp(1.-2.*f,-1.,1.))*.159155;float when=phase<up?-up:phase<1.-up?up:1.-up;")
                   TEXT("float delay=clamp(cursor-when/1.16,.0,1.);")
                   TEXT("clearMask=max(clearMask,wiped*(.961-.428*delay+.072*sin(1496.*h)));}")
                   TEXT("t*=1.-active*saturate(clearMask);");
            }
            W+=TEXT("return t;");
            auto* Covered=G.Formula(TEXT("Rain replenishment"),CMOT_Float1,W,
                {{TEXT("SCUV"),UV},{TEXT("SCT"),T},{TEXT("SCMotor"),Motor},{TEXT("SCRain"),Storm},{TEXT("SCWet"),Wet}});
            auto* Coverage=G.Formula(TEXT("Glass density"),CMOT_Float1,
                TEXT("float3 v=normalize(SCEye-SCP);float3 n=normalize(cross(ddx(SCP),ddy(SCP)));")
                TEXT("float f=saturate(1.-abs(dot(n,v)));float edge=pow(f,3.8);")
                TEXT("return clamp(SCA+.437*edge+SCT*(.112*SCD.b+.169*length(SCD.xy-.5)),.026,.891);"),
                {{TEXT("SCA"),V,4},{TEXT("SCD"),Cap},{TEXT("SCT"),Covered},{TEXT("SCP"),P},{TEXT("SCEye"),G.New<UMaterialExpressionCameraPositionWS>()}});
            G.Link(MP_Opacity,Coverage);
            G.Link(MP_Specular,G.Scalar(TEXT("GlassReflection"),.546f));
            G.Link(MP_BaseColor,G.Formula(TEXT("Laminated glazing"),CMOT_Float3,TEXT("return pow(SCV,2.2);"),{{TEXT("SCV"),V}}));
            G.Link(MP_Normal,G.Formula(TEXT("Drop meniscus"),CMOT_Float3,
                TEXT("return normalize(float3((SCB.xy-.502)*SCC*1.817,1.));"),{{TEXT("SCB"),Cap},{TEXT("SCC"),Covered}}));
            G.Link(MP_Roughness,Rough);G.Link(MP_Metallic,Metal);
        }
    }
    else if (CarCoat)
    {
        // Retain the template UV0, untinted base and panel occlusion. The film
        // over them follows the vehicle, even when a panel moves independently.
        const FString Body(TEXT("/Game/Vehicles/SportsCar/Materials/Textures/T_SportsCar_Body_"));
        auto* Raw=G.Texture(LoadObject<UTexture2D>(nullptr,*(Body+TEXT("D"))),TEXT("Substrate"),SAMPLERTYPE_Color,UV,-1430);
        auto* MRA=G.Texture(LoadObject<UTexture2D>(nullptr,*(Body+TEXT("MRA"))),TEXT("CoatingMask"),SAMPLERTYPE_Masks,UV,-1180);
        auto* Under=G.Texture(LoadObject<UTexture2D>(nullptr,*(Body+TEXT("BotN"))),TEXT("PressedSeams"),SAMPLERTYPE_Normal,UV,-880);
        if (!Raw || !MRA || !Under) return nullptr;
        auto* Wind=G.Collection(TEXT("Rain"));
        auto* SkinUV=G.Formula(TEXT("Droplet field in panel space"),CMOT_Float2,TEXT("return SCUV*15.81;"),{{TEXT("SCUV"),UV}},-1430,457);
        auto* GrainUV=G.Formula(TEXT("Wash residue"),CMOT_Float2,TEXT("return float2(-SCUV.y,SCUV.x)*3.197+.47;"),{{TEXT("SCUV"),UV}},-1430,834);
        auto* Beads=GetTexture(TEXT("Assets/Derived/WaxBeads.png"),2);
        if (!Beads) return nullptr;
        auto* Drop=G.Texture(Beads,TEXT("WaterFilm"),SAMPLERTYPE_Masks,SkinUV,361);
        auto* Map=G.Texture(Beads,TEXT("RoadSalt"),SAMPLERTYPE_Masks,GrainUV,804);
        auto* Wash=G.Formula(TEXT("Dried splash, road dust and rain"),CMOT_Float3,
            TEXT("float chip=smoothstep(.629,.775,SCSalt+.101*(SCSpeck-.5));")
            TEXT("float dirt=clamp((.013+.32*chip+.119*SCSalt)*(.13+.921*SCDirt)+.011*SCSpeck,.0,.497);")
            TEXT("float paint=smoothstep(.28,.79,SCM.r);float water=saturate(.771*SCWet+.512*SCRain);")
            TEXT("return float3(paint,dirt*(1.-.238*water),water);"),
            {{TEXT("SCSalt"),Map,4},{TEXT("SCSpeck"),Drop,4},{TEXT("SCM"),MRA},{TEXT("SCDirt"),V,4},{TEXT("SCWet"),Wet},{TEXT("SCRain"),Wind}},-578,-1420);
        auto* Color=G.Formula(TEXT("Vermilion pearl with charcoal trim"),CMOT_Float3,
            TEXT("float3 base=SCRaw*lerp(float3(.67,.716,.783),float3(.81,.057,.019),SCF.x);")
            TEXT("float3 film=lerp(float3(.196,.154,.11),float3(.069,.048,.029),SCF.z);")
            TEXT("return lerp(base*(.947+.116*SCNoise),film*max(.21,SCM.b),SCF.y);"),
            {{TEXT("SCRaw"),Raw},{TEXT("SCF"),Wash},{TEXT("SCM"),MRA},{TEXT("SCNoise"),Drop,4}});
        auto* R=G.Formula(TEXT("Pigment roughness"),CMOT_Float1,
            TEXT("return clamp(lerp(.859*SCM.g,.269+SCM.g*.281,SCF.x)+.153*SCF.y+.049*(SCNoise-.5)-.062*SCF.z,.164,.931);"),
            {{TEXT("SCF"),Wash},{TEXT("SCM"),MRA},{TEXT("SCNoise"),Map,4}});
        auto* Micro=G.Formula(TEXT("Rivulets on clearcoat"),CMOT_Float3,
            TEXT("float2 slope=(SCBeads.xy-.502)*2.;float salt=(SCSpeck-.5);")
            TEXT("float2 b=SCBottom.xy+SCF.z*(.81-.46*SCF.y)*slope+.032*float2(salt,-salt);")
            TEXT("return normalize(float3(b,max(.38,SCBottom.z)));"),
            {{TEXT("SCBeads"),Drop},{TEXT("SCSpeck"),Drop,4},{TEXT("SCF"),Wash},{TEXT("SCBottom"),Under}});
        G.Link(MP_BaseColor,Color);
        G.Link(MP_Normal,Micro);
        G.Link(MP_Roughness,R);
        G.Link(MP_Metallic,G.Formula(TEXT("Metal flake in lacquer"),CMOT_Float1,
            TEXT("return saturate((.133+.371*SCF.x)*(1.-1.39*SCF.y));"),{{TEXT("SCF"),Wash}}));
        G.Link(MP_AmbientOcclusion,MRA,3);
        G.Link(MP_CustomData0,G.Formula(TEXT("Clear layer coverage"),CMOT_Float1,
            TEXT("return saturate((.026+.949*SCF.x+.049*SCF.z)*(1.-1.71*SCF.y));"),{{TEXT("SCF"),Wash}}));
        G.Link(MP_CustomData1,G.Formula(TEXT("Weathered clear layer"),CMOT_Float1,
            TEXT("float u=.143+.078*(SCSpeck-.5)+.521*SCF.y;return clamp(u-SCF.z*(.027+.069*SCBeads.b),.045,.69);"),
            {{TEXT("SCF"),Wash},{TEXT("SCSpeck"),Map,4},{TEXT("SCBeads"),Drop}}));
    }
    else
    {
        FNode* U=UV;
        if (Terrain) U=G.Formula(TEXT("Landscape metres"),CMOT_Float2,TEXT("float3 m=SCP*.01; return float2(.116*m.x+.069*m.y-.046*m.z,.124*m.y-.061*m.x+.044*m.z);"),{{TEXT("SCP"),P}},-1230,-1210);
        if (Water) U=G.Formula(TEXT("Jialing current"),CMOT_Float2,TEXT("return SCUV*.156599+SCT*float2(-.01681,-.00531);"),{{TEXT("SCUV"),UV},{TEXT("SCT"),T}},-1230,-1210);
        if (Kind==TEXT("album"))
        {
            auto* Set=G.Scalar(TEXT("Revealed"),0.f);
            U=G.Formula(TEXT("Replace gallery poster with the player photograph"),CMOT_Float2,
                TEXT("return lerp(float2(.5034,.7534)+SCUV*float2(.4932,.2432),SCUV,SCOn);"),
                {{TEXT("SCUV"),UV},{TEXT("SCOn"),Set}},-1360,-460);
        }
        FNode* BayUV=nullptr;
        if (Bays)
        {
            auto* Eye=G.New<UMaterialExpressionCameraPositionWS>();
            auto* Plane=G.New<UMaterialExpressionPixelNormalWS>();
            // The material sits on the inside face of the structural reveal.
            // Intersect a three-dimensional room beyond it. Each aperture spans
            // a group of panes, with continuous depth across the mullions.
            BayUV=G.Formula(TEXT("Trace walls, ceiling, floor and rear wall"),CMOT_Float3,
                TEXT("float2 cell=floor(SCUV);float2 p=frac(SCUV);")
                TEXT("float3 v=SCP-SCEye;float3 N=normalize(float3(SCN.xy,.0001));")
                TEXT("float d=max(.046*length(v),dot(-v,N));float width=cell.y<4.?2.04:1.34;")
                TEXT("float2 ray=float2(dot(v.xy,float2(-N.y,N.x))/width,-v.z)/max(1.,d);")
                TEXT("float2 t=abs(step(0.,ray)-p)/max(abs(ray),.0001);")
                TEXT("float depth=min(min(t.x,t.y),1.22);float2 hit=p+ray*depth;")
                TEXT("float2 q=.5+(hit-.5)/(1.+depth*.94);")
                TEXT("q=.5+(q-.5)*float2(.9609375,.9453125);")
                TEXT("return float3((cell+q)*float2(.25,.125),depth);"),
                {{TEXT("SCUV"),UV},{TEXT("SCN"),Plane},{TEXT("SCP"),P},{TEXT("SCEye"),Eye}},-1750,-839);
            U=G.Formula(TEXT("Reproject into the room atlas"),CMOT_Float2,TEXT("return SCB.xy;"),{{TEXT("SCB"),BayUV}},-1460,-774);
        }
        auto* Color=G.Texture(C,TEXT("Pigment"),SAMPLERTYPE_Color,U,-660);
        if (Bays && Color)
        {
            Color->MipValueMode=TMVM_MipBias;
            Color->MipValue.Connect(0,G.Scalar(TEXT("InteriorMipBias"),-1.14f));
        }
        auto* Normal=G.Texture(N,TEXT("Relief"),SAMPLERTYPE_Normal,U,-295);
        auto* Pack=G.Texture(A,TEXT("OcclusionRoughMetal"),SAMPLERTYPE_Masks,U,90);
        FString Base=Terrain ? TEXT("float3 p0=SCP*.01; float r0=sin(p0.y*.79+p0.z*.41+cos(.277*p0.x))*cos(p0.x*.457-p0.z*.73+.66*sin(p0.x*.17));")
            TEXT("float r1=sin(p0.x*.21+p0.y*.17+sin(p0.z*.23))*.38+sin(.312*p0.y-.18*p0.x)*.2;")
            TEXT("float3 c=lerp(float3(.078,.184,.115),float3(.289,.442,.241),saturate(.5+.37*r0+r1));") : TEXT("float3 c=pow(saturate(SCV),2.2);");
        FNode* Weathering=nullptr;
        if (Ground || (Kind==TEXT("surface") && Pack && !Mask))
        {
            auto* Stain=G.Formula(TEXT("Unaligned weathering"),CMOT_Float2,
                Ground ? TEXT("float2 q=SCP.xy*.00138;return float2(q.x+.359*q.y,q.y-.359*q.x);") :
                         TEXT("float3 m=SCP*.01;return float2(.49*m.x+.387*m.y+.036*m.z,.203*m.z-.081*m.x+.095*m.y);"),{{TEXT("SCP"),P}},-1340,2240);
            Weathering=G.Texture(GetTexture(TEXT("Assets/PolyHaven/concrete_moss/Diffuse_4k.jpg"),0),TEXT("WeatheredSurface"),SAMPLERTYPE_Color,Stain,2220);
            if (!Weathering) return nullptr;
        }
        FNode* Iris=nullptr;
        FNode* LensUV=nullptr;
        FNode* Pores=nullptr;
        FNode* ShellDrops=nullptr;
        if (Shell)
        {
            auto* Beads=GetTexture(TEXT("Assets/Derived/WaxBeads.png"),2);
            auto* Ripple=G.Formula(TEXT("Damp ripstop"),CMOT_Float2,TEXT("return SCUV*3.117+float2(.114,.71);"),{{TEXT("SCUV"),UV}},-1430,962);
            if (!Beads) return nullptr;
            ShellDrops=G.Texture(Beads,TEXT("FineDroplets"),SAMPLERTYPE_Masks,Ripple,959);
        }
        UMaterialExpressionVectorParameter* Dye=nullptr;
        if (Woven || Inner)
        {
            Dye=G.New<UMaterialExpressionVectorParameter>();
            Dye->ParameterName=TEXT("FabricDye");
            Dye->bUseCustomPrimitiveData=true;
            Dye->PrimitiveDataIndex=0;
            Dye->DefaultValue=FLinearColor::Black;
            Dye->UpdateParameterGuid(true,false);
            auto* UThread=G.Formula(TEXT("Cotton scale"),CMOT_Float2,Inner ? TEXT("return SCUV*2.42;") : Shell ? TEXT("return SCUV*2.746;") : TEXT("return SCUV*10.67;"),{{TEXT("SCUV"),UV}},-1260,1670);
            auto* Knit=GetTexture(TEXT("Assets/PolyHaven/cotton_jersey/nor_dx_4k.jpg"),1);
            Pores=G.Texture(Knit,TEXT("Twist"),SAMPLERTYPE_Normal,UThread,1900);
            if (!Pores) return nullptr;
        }
        if (Eyes)
        {
            auto* IrisMap=GetTexture(TEXT("Assets/Derived/Faces/T_Iris001_01_D.png"),0);
            auto* Gaze=G.New<UMaterialExpressionVectorParameter>();
            Gaze->ParameterName=TEXT("Fixation");
            Gaze->bUseCustomPrimitiveData=true;
            Gaze->PrimitiveDataIndex=4;
            Gaze->DefaultValue=FLinearColor::Black;
            Gaze->UpdateParameterGuid(true,false);
            LensUV=G.Formula(TEXT("Eye axis and drift"),CMOT_Float2,
                TEXT("float t=SCT+SCSight.z; float2 micro=.0015*float2(sin(t*6.3)+.31*sin(15.2*t),cos(t*4.7));")
                TEXT("return SCUV-float2(.5,.525)-micro-SCSight.xy;"),
                {{TEXT("SCUV"),UV},{TEXT("SCT"),T},{TEXT("SCSight"),Gaze}},-1320,1970);
            auto* Aperture=G.Formula(TEXT("Corneal aperture"),CMOT_Float2,
                TEXT("return clamp(SCLens*3.04+.5,.001,.999);"),
                {{TEXT("SCLens"),LensUV}},-1290,1720);
            Iris=G.Texture(IrisMap,TEXT("IrisDetail"),SAMPLERTYPE_Color,Aperture,1650);
            if (!Iris) return nullptr;
            Base=TEXT("float r=length(SCLens); float3 sclera=max(SCMap,0.)*(.829-.187*smoothstep(.228,.396,r));")
                 TEXT("float3 iris=max(SCIris,0.)*float3(1.39,1.27,1.19)*lerp(1.,.257,smoothstep(.10,.147,r));")
                 TEXT("iris*=.911+.433*smoothstep(-.027,.103,SCLens.y);")
                 TEXT("float3 c=lerp(iris,sclera,smoothstep(.14,.1545,r));");
        }
        else if (Woven)
        {
            Base+=TEXT("if(SCA<.998){float3 edge=saturate((SCV-SCA)/max(.001,1.-SCA));c=lerp(pow(edge,2.2),max(SCMap,0.),SCA);}else c*=max(SCMap,0.);");
        }
        else if (C && !Water) Base+=TEXT("c*=max(SCMap,0.);");
        if (Commuter)
        {
            Base+=TEXT("float energy=dot(c,float3(.263,.598,.139));c*=.896-.234*smoothstep(.232,.813,energy);");
            if (Pack)
            {
                G.Link(MP_CustomData0,G.Formula(TEXT("Varnish on traffic"),CMOT_Float1,
                       TEXT("float tyre=1.-smoothstep(.679,.96,SCP.g);return saturate((.792+.196*SCWet)*tyre);"),
                       {{TEXT("SCP"),Pack},{TEXT("SCWet"),Wet}}));
                G.Link(MP_CustomData1,G.Formula(TEXT("Varnish smoothness"),CMOT_Float1,
                       TEXT("return clamp(.052+.194*SCP.g*SCP.g-.038*SCWet,.061,.231);"),
                       {{TEXT("SCP"),Pack},{TEXT("SCWet"),Wet}}));
            }
        }
        if (Oil)
        {
            // Convection bends the oil slicks. Evaluate noise only over the
            // small liquid surface. Four rotated scales avoid a periodic weave.
            FString Sim=TEXT("struct SCStockNoise{")
                TEXT("float H(float2 i){float3 p3=frac(float3(i.xyx)*float3(.1031,.11369,.13787));p3+=dot(p3,p3.yzx+19.19);return frac((p3.x+p3.y)*p3.z);}")
                TEXT("float N(float2 p){float2 a=floor(p),f=frac(p);f=f*f*(3.-2.*f);return lerp(lerp(H(a),H(a+float2(1,0)),f.x),lerp(H(a+float2(0,1)),H(a+1.),f.x),f.y);}};SCStockNoise nb;")
                TEXT("float2 p=SCP.xy-float2(12000.,200.);float t=SCT;")
                TEXT("float2x2 rot=float2x2(.761,-.649,.649,.761);")
                TEXT("float2 flow=float2(nb.N(p*.112+float2(t*.32,t*.08)),nb.N(p*.093+float2(-t*.15,.27*t)+33.))-0.5;")
                TEXT("float2 q=p+flow*3.79;float curl=nb.N(q*.32+float2(.47*t,.15*t));")
                TEXT("q+=.65*float2(curl,nb.N(.47*q-.42*t));")
                TEXT("float2 a0=mul(rot,q);float2 a1=mul(rot,a0);float2 a2=mul(rot,a1);")
                TEXT("float film=.46*nb.N(.176*q+float2(.211*t,0.))+.31*nb.N(.488*a0+.31*flow-.29*t)+.17*nb.N(1.19*a1+.43*t)+.06*nb.N(3.963*a2-.39*t);")
                TEXT("float pulp=(film-.523)*2.96;float oil=smoothstep(-.403,.317,pulp);")
                TEXT("float2 x=mul(rot,q*.497);float2 id=floor(x),uv=frac(x)-.5;")
                TEXT("float rng=nb.H(id+11.72);uv-=.318*(float2(rng,nb.H(id-3.91))-.5);float r=length(uv);")
                TEXT("float age=frac(t*(1.29+.93*rng)+rng*18.673);float ring=r-(.031+.211*age);")
                TEXT("float fizz=exp(-ring*ring*628.)*(1.-age)*smoothstep(.31,.56,rng);")
                TEXT("float scum=smoothstep(.701,.88,nb.N(2.77*a1+float2(.311*t,.416*t))+.202*flow.y);");
            Base+=Sim+TEXT("c=lerp(float3(.031,.0032,.00067),float3(.206,.018,.0012),oil);")
                +TEXT("c+=float3(.199,.087,.0068)*(smoothstep(.42,.74,pulp)+.57*scum)+fizz*float3(.177,.092,.0125);");
            auto* R=G.Formula(TEXT("Rolling boil and capillary ripples"),CMOT_Float3,
                Sim+TEXT("float z=.034*pulp+.031*fizz+.024*curl+.009*scum;float3 a=ddx(SCP);float3 b=ddy(SCP);")
                    +TEXT("a.z+=ddx(z);b.z+=ddy(z);float3 n=normalize(cross(a,b));return normalize(float3(n.xy*sign(n.z),.95));"),{{TEXT("SCP"),P},{TEXT("SCT"),T}});
            G.Link(MP_Normal,R);
            G.Link(MP_Specular,G.Scalar(TEXT("OilFresnel"),.398f));
        }
        if (Beef)
        {
            Base+=TEXT("float3 a=SCP*1.773;float lean=sin(a.y*4.3+sin(a.z*2.11+sin(a.x*.87))*2.2+1.66*sin(a.y*1.37+a.x*.81));")
                  TEXT("float thread=sin(a.x*6.73+.86*sin(a.z*4.32)+.74*sin(a.y*8.3));float v=smoothstep(.693,.988,lean+.29*thread);")
                  TEXT("c=lerp(c*float3(.75,.63,.63),float3(.67,.401,.282),v*.694);");
        }
        if (Skin)
        {
            auto* Tile=G.Formula(TEXT("Pore scale"),CMOT_Float2,TEXT("return SCUV*16.88;"),{{TEXT("SCUV"),UV}},-1290,1810);
            Pores=G.Texture(GetTexture(TEXT("Assets/Derived/Faces/T_SkinMicro3_N.png"),1),TEXT("SkinPores"),SAMPLERTYPE_Normal,Tile,1790);
            if (!Pores) return nullptr;
            Base+=TEXT("c*=float3(1.012,1.045,1.092)*(.963+.037*SCMicro.z);");
            G.Link(MP_Opacity,G.Scalar(TEXT("Transmission"),.602f));
            G.Link(MP_Specular,G.Scalar(TEXT("SkinOil"),.417f));
        }
        if (Woven || Inner)
        {
            const FString Profile=Str(Opt,TEXT("clothProfile"));
            if (Profile==TEXT("shell"))
            {
                Base+=TEXT("float inset=smoothstep(.524,.561,SCUV.y)*(1.-smoothstep(.445,.498,SCUV.x));")
                      TEXT("float v=dot(SCMap,float3(.266,.602,.132));float sat=smoothstep(.024,.128,v)*inset;")
                      TEXT("float3 sleeve=float3(.0144,.0198,.0237)*clamp(.62+v*1.38,.641,1.397);")
                      TEXT("float2 p=SCUV*512.;float yoke=(1.-smoothstep(.2,.9,p.y-109.4+21.*pow(abs(p.x-121.)/71.,2.)))*(1.-step(243.,p.x));")
                      TEXT("float seam=step(270.,p.y)*(1.-step(240.,p.x))*(1.-smoothstep(.01,1.01,abs(p.y-323.+.244*abs(p.x-192.))));")
                      TEXT("float3 lining=float3(.906,1.059,1.235)*(.004+.578*pow(max(.0001,c),.866));")
                      TEXT("c=lerp(lining,sleeve,sat);c*=lerp(float3(1.,1.,1.),float3(.767,.785,.777),yoke);")
                      TEXT("float2 q=SCUV*143.;float2 filt=1.-smoothstep(.29,.94,fwidth(q));")
                      TEXT("float2 rib=(1.-smoothstep(0.,.128,abs(frac(q)-.5)))*filt;")
                      TEXT("c*=.938+.199*max(rib.x,rib.y)+.307*seam;")
                      TEXT("float coat=saturate((.678+.473*sin(p.x*.091+2.3*cos(p.y*.149))-.473*SCFiber)*SCWet);")
                      TEXT("c*=1.-.19*coat;");
            }
            if (Profile==TEXT("lower"))
            {
                Base+=TEXT("float luma=dot(c,float3(.212,.68,.108));float seam=smoothstep(.096,.457,luma);")
                    TEXT("c*=lerp(float3(.929,.966,.986),float3(.285,.211,.156),seam);")
                    TEXT("float v=.5+.5*sin(SCUV.y*114.+sin(SCUV.x*67.)*.75)*cos(SCUV.x*71.2);")
                    TEXT("c*=.902+.169*v-SCWet*.126*(1.-v);");
            }
            if (Profile==TEXT("rib"))
            {
                Base+=TEXT("float ribU=SCUV.x*77.;float stripe=cos(ribU*6.2831853);")
                    TEXT("float pick=1.-smoothstep(.26,.57,fwidth(ribU));float ends=.5+.5*sin(SCUV.y*93.32+sin(ribU*.138)*2.);")
                    TEXT("float thread=lerp(.95,.936+.131*stripe+.021*ends,pick);")
                    TEXT("c*=thread*(1.-.149*SCWet*(.72+.28*ends));");
            }
            if (Profile==TEXT("shirt"))
                Base+=TEXT("c=pow(saturate(c*3.8),.57)*float3(.815,.858,.97);");
            if (Profile==TEXT("hood"))
                Base+=TEXT("float dyeRaw=dot(max(SCMap,0.),float3(.254,.525,.221)); c=pow(saturate(.002+13.*dyeRaw),.47)*float3(.675,.716,.821);");
            Base+=TEXT("float density=dot(c,float3(.299,.587,.114)); float dyeMask=saturate(dot(SCDye,SCDye)*12.);");
            if (Profile!=TEXT("lower")) Base+=TEXT("c=lerp(c,(.82*density+.18*c)*SCDye,dyeMask*.878);");
            Base+=TEXT("c*=.974+.033*SCMicro.z+.197*(SCMicro.y-.28*SCMicro.x);");
            G.Link(MP_Specular,G.Scalar(TEXT("ClothSheen"),Shell?.201f:.253f));
        }
        if (Glazing)
        {
            auto* Eye=G.New<UMaterialExpressionCameraPositionWS>();
            auto* Alpha=G.Formula(TEXT("Smudges and oblique glass"),CMOT_Float1,
                TEXT("float3 v=normalize(SCEye-SCP);float3 n=normalize(cross(ddx(SCP),ddy(SCP)));")
                TEXT("float f=1.-abs(dot(n,v));float a=sin(243.*SCUV.x+sin(4.*SCUV.y));")
                TEXT("return clamp(SCA+.47*f*f*f*f+.004*a,.012,.68);"),{{TEXT("SCUV"),UV},{TEXT("SCA"),V,4},{TEXT("SCP"),P},{TEXT("SCEye"),Eye}});
            G.Link(MP_Opacity,Alpha);
            G.Link(MP_Specular,G.Scalar(TEXT("GlassReflection"),.48f));
        }
        if (Eyes) G.Link(MP_Specular,G.Scalar(TEXT("Cornea"),.7f));
        if (Weathering)
        {
            Base+=TEXT("float grime=1.-smoothstep(.053,.123,SCDirt.g);float deposits=smoothstep(.114,.212,SCDirt.g);");
            if (Ground) Base+=TEXT("c*=.976-.33*grime+.233*deposits;");
            else Base+=TEXT("c*=1.039-grime*float3(.174,.183,.163)+.097*deposits;");
        }
        if (Ground || Terrain)
        {
            Base+=TEXT("float2 p=SCP.xy*.01; float n=sin(.81*p.x+.31*p.y+sin(p.y*1.37))*sin(.47*p.y+sin(.531*p.x)); c*=.91+.09*n;");
            if (Ground) Base+=TEXT("c*=lerp(1.,.48+.116*n,SCWet);");
        }
        else if (!Water && !Human && !Light && !Oil && !Beef)
        {
            Base+=TEXT("float3 p=SCP*.01; float dust=.5+.5*sin(p.z*1.15+sin(.81*p.y+p.x*.71))*sin(.39*p.x+sin(p.z)); c*=1.-.052*dust;");
        }
        FNode* RiverSlope=Normal;
        if (Bays) Base=TEXT("float2 p=frac(SCUV);float t=frac(dot(floor(SCUV),float2(.131,.347)));")
            TEXT("float glass=.82+.31*t;float3 c=float3(.029,.048,.058)*glass+.112*SCMap;")
            TEXT("float haze=.028*sin(1.3*p.x+SCP.z*.008)*sin(SCP.x*.054+SCP.y*.031+3.*p.y);")
            TEXT("c*=(.961+.067*SCV+.24*haze);");
        if (Water) Base+=TEXT("c*=.351+.058*sin(SCP.x*.00083+SCP.y*.00047+sin(SCP.y*.00057)*1.8);");
        if (Towers)
        {
            // Bay counts come from the footprint and storeys. Carry the same
            // mullions from daylight through to night. The lumen pass sees
            // the window radiance as part of the actual tower, not a sprite.
            Base+=TEXT("float2 cell=abs(frac(SCUV)-.5);float facadeStyle=smoothstep(.43,.52,SCA);")
                  TEXT("float2 extent=lerp(float2(.336,.337),float2(.473,.424),facadeStyle);")
                  TEXT("float2 frame=smoothstep(extent-.037,extent+.037,cell);float glass=1.-max(frame.x,frame.y);")
                  TEXT("float mull=lerp(.57,1.,smoothstep(.01,.04,cell.x));")
                  TEXT("float shade=.83+.105*sin(SCUV.y*1.5+sin(floor(SCUV.x*.33)*2.5))+float(floor(SCUV.y)-floor(SCUV.y/5.)*5.)*.035;")
                  TEXT("c=lerp(c,c*lerp(float3(.153,.191,.223),float3(.561,.687,.766),facadeStyle)*shade*mull,glass);");
        }
        if (Fall)
        {
            // SCUV.y is the flight time of a ballistic parcel. Moving in this
            // coordinate keeps ribbons, froth and the Niagara spray in sync.
            Base+=TEXT("float f=SCUV.y-SCT;float u=SCUV.x; c*=.77+.16*sin(31.7*f+u*5.2+sin(11.6*f))+.07*cos(73.2*f+u*31.6);");
            G.Link(MP_Opacity,G.Formula(TEXT("Intermittent sheets"),CMOT_Float1,
                TEXT("float u=SCUV.x; float v=SCUV.y-SCT; float e=smoothstep(.0,.21,.5-abs(frac(u)-.5));")
                TEXT("float a=sin(u*20.07+1.214*sin(v*9.66+u*3.3)); float b=cos(u*61.9+v*14.67+sin(u*3.11-v*29.));")
                TEXT("float c=sin(u*4.55+31.*v+sin(v*14.27)); float w=.533+.185*a+.14*b+.22*c;")
                TEXT("return e*SCA*saturate(w+.133*cos(78.1*v+u*13.4));"),{{TEXT("SCUV"),UV},{TEXT("SCT"),T},{TEXT("SCA"),V,4}}));
            G.Link(MP_Normal,G.Formula(TEXT("Silvery striations"),CMOT_Float3,
                TEXT("float u=SCUV.x;float v=SCUV.y-SCT;return normalize(float3(.35*sin(u*21.83+v*7.36+sin(12.8*v)),.16*cos(v*39.3+sin(6.2*u)),1.));"),
                {{TEXT("SCUV"),UV},{TEXT("SCT"),T}}));
        }
        Base+=TEXT("return min(c*SCGain,float3(.99,.99,.99));");
        auto* Pigment=G.Formula(TEXT("Albedo, scale and weather"),CMOT_Float3,Base,{{TEXT("SCV"),Terrain ? nullptr : V},{TEXT("SCDirt"),Weathering},{TEXT("SCMap"),Color},{TEXT("SCGain"),TintGain},{TEXT("SCA"),(Woven || Towers)?V:nullptr,4},{TEXT("SCDye"),Dye},{TEXT("SCFiber"),ShellDrops,4},{TEXT("SCMicro"),Pores},{TEXT("SCIris"),Iris},{TEXT("SCLens"),LensUV},{TEXT("SCP"),P},{TEXT("SCWet"),Wet},{TEXT("SCUV"),UV},{TEXT("SCT"),T}},-750,-1010);
        if (Leaf) G.Link(MP_SubsurfaceColor,G.Formula(TEXT("Transmitted foliage"),CMOT_Float3,TEXT("return SCLeaf*float3(.443,.498,.272);"),{{TEXT("SCLeaf"),Pigment}}));
        if (Mask && Color) G.Link(MP_OpacityMask,Color,4);
        if (!Light)
        {
            G.Link(MP_BaseColor,Pigment);
            FString RCode=Pack && !Water ? TEXT("float r=lerp(SCR,SCARM.g,.68);") : TEXT("float r=SCR;");
            if (Ground)
            {
                RCode+=TEXT("float2 p=SCP.xy*.01;float a=.5+.25*sin(1.8*p.y+1.2*sin(.7*p.x))*sin(2.14*p.x+.4*p.y)+.18*sin(.91*p.x+2.4*p.y+sin(5.1*p.x))+.08*sin(8.*p.y+sin(p.x*7.2));");
                if (Pack) RCode+=TEXT("a+=.444*(.757-SCARM.g);");
                RCode+=TEXT("a+=.205*(.53-smoothstep(.059,.142,SCDirt.g));float puddles=smoothstep(.433,.603,a+.269*(SCWet-.79));")
                       TEXT("r=lerp(r,lerp(r*.678,.061+.052*smoothstep(.101,.169,SCDirt.g),puddles),saturate(SCWet*1.39));");
            }
            else if (!Human && !Water) RCode+=TEXT("r*=1.-.088*SCWet;");
            if (Weathering && !Ground) RCode+=TEXT("r=clamp(r+.143*(.44-smoothstep(.059,.135,SCDirt.g)),.151,.95);");
            if (Oil) RCode+=TEXT("r=clamp(r+.061+.031*sin(SCP.x*1.27+sin(SCP.y*3.32))+.032*sin(SCP.y*3.799+.76*sin(SCP.x*1.39)),.117,.276);");
            if (Skin) RCode+=TEXT("float nose=1.-smoothstep(.039,.145,length((SCUV-float2(.5,.461))*float2(1.5,.85)));r+=.239*(1.-SCMicro.z)-.081*nose+.019*SCMicro.y;");
            if (Woven || Inner) RCode+=TEXT("r=clamp(.25+r*.694+.08*SCMicro.y,.511,.904);");
            if (Shell) RCode+=TEXT("r=clamp(.689+.067*SCMicro.x+.083*SCFiber-.113*SCWet-.312*SCWet*SCBeads.b,.239,.86);");
            if (Drawing) RCode+=TEXT("float skin=smoothstep(.672,.734,SCA); float eye=smoothstep(.881,.913,SCA); float yarn=1.-smoothstep(.062,.12,SCA);")
                TEXT("float nap=.038*(SCRead.g+.44*SCRead.b-.61);r=lerp(r+nap-.068*SCWet*yarn,.649,skin); r=lerp(r,.204,eye);");
            if (Commuter && Pack) RCode+=TEXT("r=lerp(.089+.168*SCARM.g,r,smoothstep(.608,.928,SCARM.g));");
            if (Bays) RCode+=TEXT("float2 p=frac(SCUV);r+=.062*frac(dot(floor(SCUV),float2(.737,.313)))+.061*(1.-smoothstep(.0,.19,1.-p.y));");
            if (Towers) RCode+=TEXT("float2 d=abs(frac(SCUV)-.5);r=.197+.346*smoothstep(.341,.452,max(d.x,d.y))+.106*frac(floor(SCUV.x)*.517);");
            if (Locks) RCode+=TEXT("r+=.112*SCUV.y+.037*sin(SCUV.y*21.76);");
            if (Eyes) RCode+=TEXT("r=.074+.141*smoothstep(.135,.315,length(SCUV-.5));");
            RCode+=TEXT("return clamp(r,.045,.98);");
            auto* R1=G.Formula(TEXT("Wet roughness and puddles"),CMOT_Float1,RCode,{{TEXT("SCA"),Drawing?V:nullptr,4},{TEXT("SCRead"),Drawing?Pigment:nullptr},{TEXT("SCDirt"),Weathering},{TEXT("SCR"),Rough},{TEXT("SCFiber"),ShellDrops,4},{TEXT("SCBeads"),ShellDrops},{TEXT("SCARM"),Pack},{TEXT("SCP"),P},{TEXT("SCWet"),Wet},{TEXT("SCMicro"),Pores},{TEXT("SCUV"),UV}});
            G.Link(MP_Roughness,R1);
            if (Pack && !Water)
            {
                G.Link(MP_AmbientOcclusion,Pack,1);
                G.Link(MP_Metallic,G.Formula(TEXT("Metals"),CMOT_Float1,TEXT("return saturate(max(SCM,SCMap.b));"),{{TEXT("SCM"),Metal},{TEXT("SCMap"),Pack}}));
            }
            else G.Link(MP_Metallic,Metal);
            if (Shell)
            {
                G.Link(MP_Normal,G.Formula(TEXT("Reinforcement grid, yarn and rain"),CMOT_Float3,
                    TEXT("float2 a=SCUV*143.;float2 f=1.-smoothstep(.223,.95,fwidth(a));")
                    TEXT("float2 grid=sin(a*6.283185)*pow(abs(cos(a*3.14159)),8.)*f;")
                    TEXT("float2 slope=.527*SCMicro.xy+.112*grid+.811*(SCDrop.xy-.50196)*SCWet;")
                    TEXT("return normalize(float3(slope,1.));"),
                    {{TEXT("SCMicro"),Pores},{TEXT("SCUV"),UV},{TEXT("SCWet"),Wet},{TEXT("SCDrop"),ShellDrops}}));
            }
            else if (Bays)
            {
                G.Link(MP_Normal,G.Formula(TEXT("Insulating glass deflection"),CMOT_Float3,
                    TEXT("float2 q=frac(SCUV);float a=.008+.012*frac(dot(floor(SCUV),float2(.814,.719)));")
                    TEXT("float2 n=sin(q*float2(12.56637,6.28318))*a; return normalize(float3(n,1.));"),{{TEXT("SCUV"),UV}}));
            }
            else if (Inner || (Woven && !Normal))
            {
                G.Link(MP_Normal,G.Formula(TEXT("Gusset weave"),CMOT_Float3,TEXT("return normalize(float3(.511*SCMicro.xy,1.));"),{{TEXT("SCMicro"),Pores}}));
            }
            if (Normal)
            {
                FNode* NOut=Normal;
                if (Water)
                {
                    auto* U2=G.Formula(TEXT("Opposing wave"),CMOT_Float2,TEXT("return mul(float2x2(.8216,-.5699,.5699,.8216),SCUV)*.46455+SCT*float2(-.02681,.0094);"),{{TEXT("SCUV"),UV},{TEXT("SCT"),T}},-1260,1560);
                    auto* N2=G.Texture(N,TEXT("Relief"),SAMPLERTYPE_Normal,U2,525);
                    auto* U3=G.Formula(TEXT("Drift on wide bend"),CMOT_Float2,TEXT("return mul(float2x2(.970,.242,-.242,.970),SCUV)*.06934+SCT*float2(-.00976,.0064);"),{{TEXT("SCUV"),UV},{TEXT("SCT"),T}},-1320,1710);
                    auto* N3=G.Texture(N,TEXT("Relief"),SAMPLERTYPE_Normal,U3,742);
                    auto* U4=G.Formula(TEXT("Fetch"),CMOT_Float2,TEXT("return float2(-SCUV.y,SCUV.x)*1.8234+SCT*float2(-.0224,-.0841);"),{{TEXT("SCUV"),UV},{TEXT("SCT"),T}},-1300,1820);
                    auto* N4=G.Texture(N,TEXT("Relief"),SAMPLERTYPE_Normal,U4,899);
                    RiverSlope=G.Formula(TEXT("Wind, fetch and crossing swells"),CMOT_Float3,
                        TEXT("float2 p=SCP.xy*.01;float2 v=mul(float2x2(.8216,.5699,-.5699,.8216),SCN2.xy);")
                        TEXT("float2 c=mul(float2x2(.970,-.242,.242,.970),SCN3.xy);")
                        TEXT("float2 a=.91*SCN.xy+v*.785+c*.77+float2(SCN4.y,-SCN4.x)*(.392+.317*SCRain);")
                        TEXT("float wind=.893+.192*sin(dot(p,float2(.069,.093))-.31*SCT+sin(.057*p.y-.109*SCT))+.121*SCRain;")
                        TEXT("float2 b=.165*wind*a+.007*float2(sin(.403*p.x+.177*p.y-.73*SCT),cos(.551*p.y+.113*p.x+sin(.17*p.x)-.49*SCT));")
                        TEXT("return normalize(float3(b,1.));"),
                        {{TEXT("SCN"),Normal},{TEXT("SCN2"),N2},{TEXT("SCN3"),N3},{TEXT("SCN4"),N4},{TEXT("SCP"),P},{TEXT("SCT"),T},{TEXT("SCRain"),G.Collection(TEXT("Rain"))}});
                    NOut=RiverSlope;
                }
                else if (Woven && Str(Opt,TEXT("clothProfile"))==TEXT("rib"))
                {
                    NOut=G.Formula(TEXT("Rib knit and jersey yarn"),CMOT_Float3,
                        TEXT("float u=SCUV.x*77.;float pick=1.-smoothstep(.18,.54,fwidth(u));")
                        TEXT("return normalize(float3(SCN.xy*1.16+.298*SCMicro.xy+float2(.211*pick*sin(u*6.2831853),0),SCN.z));"),
                        {{TEXT("SCUV"),UV},{TEXT("SCN"),Normal},{TEXT("SCMicro"),Pores}});
                }
                else if (Woven)
                {
                    NOut=G.Formula(TEXT("Yarn and folds"),CMOT_Float3,TEXT("return normalize(float3(SCN.xy*1.29+.442*SCMicro.xy,SCN.z));"),{{TEXT("SCN"),Normal},{TEXT("SCMicro"),Pores}});
                }
                else if (Ground)
                {
                    NOut=G.Formula(TEXT("Puddles and raindrop rings"),CMOT_Float3,
                        TEXT("float2 p=SCP.xy*.01;float wet=saturate(SCWet*1.27)*smoothstep(.12,.44,.56-SCR);float2 n=SCN.xy*lerp(1.123,.123,wet);")
                        TEXT("float2 q=p*2.07;float2 cell=floor(q);float2 st=frac(q)-.5;float2 rnd=frac(sin(float2(dot(cell,float2(73.31,64.7)),dot(cell,float2(27.59,13.131))))*9231.174);")
                        TEXT("st-=.31*(rnd-.5);float scale=length(st);float t=frac(SCT*(1.63+.64*rnd.y)+rnd.x);float r=scale-.364*t;")
                        TEXT("float h=cos(147.*r)*exp(-r*r*1374.)*(1.-t)*smoothstep(.0,.023,scale)*(1.-smoothstep(.24,.302,scale));")
                        TEXT("n+=SCRain*wet*h*.093*st/max(.017,scale);return normalize(float3(n,1.));"),
                        {{TEXT("SCN"),Normal},{TEXT("SCWet"),Wet},{TEXT("SCR"),R1},{TEXT("SCP"),P},{TEXT("SCRain"),G.Collection(TEXT("Rain"))},{TEXT("SCT"),T}});
                }
                if (Skin)
                {
                    NOut=G.Formula(TEXT("Surface normal and pore relief"),CMOT_Float3,TEXT("return normalize(float3(SCN.xy+.246*SCMicro.xy,SCN.z));"),{{TEXT("SCN"),Normal},{TEXT("SCMicro"),Pores}});
                }
                if (Eyes)
                {
                    NOut=G.Formula(TEXT("Cornea and sclera"),CMOT_Float3,TEXT("float r=length(SCUV-.49); return normalize(float3(SCN.xy*.44*smoothstep(.142,.22,r),1.));"),{{TEXT("SCN"),Normal},{TEXT("SCUV"),UV}});
                }
                G.Link(MP_Normal,NOut);
            }
        }
        if (Water && C)
        {
            auto Param=[&G](const TCHAR* Name)
            {
                auto* Node=G.New<UMaterialExpressionVectorParameter>();
                Node->ParameterName=Name;
                Node->DefaultValue=FLinearColor::Black;
                Node->UpdateParameterGuid(true,false);
                return Node;
            };
            auto* RT=G.New<UMaterialExpressionTextureObjectParameter>();
            RT->ParameterName=TEXT("BankImage");
            RT->Texture=C;
            RT->SamplerType=SAMPLERTYPE_Color;
            RT->UpdateParameterGuid(true,false);
            auto* Reflection=G.Formula(TEXT("Jialing bank radiance"),CMOT_Float3,
                TEXT("float3 d=SCP-SCEye; float f=dot(d,SCLook); if(f<1. || SCWeight<.0001)return 0.;")
                TEXT("float2 uv=float2(dot(d,SCSide),dot(d,SCRise))/max(1.,f)+.5;")
                TEXT("float2 edge=saturate((.5-abs(uv-.5))*15.); float fres=.21+.79*pow(1.-saturate(d.z/length(d)),3.2);")
                TEXT("float2 n=SCN.xy;float2 dir=normalize(d.xy+.00001);")
                TEXT("float a=dot(dir,n);float b=dot(float2(dir.y,-dir.x),n);")
                TEXT("float c=saturate((abs(a)+abs(b))*5.61);")
                TEXT("float trans=saturate(.38+f*.000017);")
                TEXT("float widen=.189-.079*smoothstep(11420.,34200.,f);")
                TEXT("uv+=float2(widen*b,(1.645-.519*smoothstep(14500.,32100.,f))*a)*trans;")
                TEXT("float3 total=0.; [unroll] for(int i=-4;i<=4;i++){float2 off=float2(.000764*sin(i*11.49),.0086*i)*trans*(1.+.83*c);")
                TEXT("float3 col=max(0.,Texture2DSampleLevel(SCRef,SCRefSampler,clamp(uv+off,.001,.999),0).rgb);")
                TEXT("float m=max(col.x,max(col.y,col.z)); col*=lerp(.115,smoothstep(.026,.479,m),saturate(SCNight));")
                TEXT("total+=col*(1.-.163*abs(i))/(1.+m*.053);}")
                TEXT("float strength=lerp(.259,.835,smoothstep(12900.,44300.,f))*max(.16,1.+2.196*a+1.794*b-.246*c)*SCWeight;")
                TEXT("float3 color=total*lerp(float3(.947,.932,.92),float3(.932,1.046,1.297),smoothstep(16600.,49000.,f)*SCNight)*strength*fres*edge.x*edge.y;")
                TEXT("float2 p=(SCP.xy-SCShip.xy)*.01; float2 axis=SCForward.xy;")
                TEXT("float2 u=float2(dot(p,axis),dot(p,float2(axis.y,-axis.x)));")
                TEXT("if(dot(axis,axis)>.75 && abs(u.y)<38. && u.x<24. && u.x>-123.){")
                TEXT("float tail=21.6-u.x;float flank=abs(u.y);float ang=flank-.246*tail+1.32*n.x;")
                TEXT("float sec=flank-4.62+.61*sin(.43*tail+5.83*n.y)+min(0.,.63*(tail-7.));")
                TEXT("float coil=1.82*ang+.64*sin(5.72*ang-2.16*SCT)+2.44*n.y;")
                TEXT("float side=exp(-.23*sec*sec)*(1.-smoothstep(32.,64.,tail));")
                TEXT("float stern=smoothstep(40.6,46.1,tail)*exp(-.039*flank*flank)*(1.-smoothstep(49.,127.,tail));")
                TEXT("float broad=exp(-.14*ang*ang)*(.292+.384*abs(sin(coil)));")
                TEXT("float foam=(.71*side+.76*stern+broad)*smoothstep(0.,4.,tail)*(1.-smoothstep(61.,119.,tail));")
                TEXT("float chop=smoothstep(-.37,.807,.34*sin(1.73*tail+u.y*4.-SCT*3.1)+13.*n.y+6.*n.x);")
                TEXT("color+=float3(.434,.58,.626)*foam*(.183+.817*chop)*lerp(2.19,.55,SCNight);}")
                TEXT("return color;"),
                {{TEXT("SCP"),P},{TEXT("SCT"),T},{TEXT("SCN"),RiverSlope},{TEXT("SCRef"),RT},{TEXT("SCNight"),Night},
                 {TEXT("SCEye"),Param(TEXT("BankEye"))},{TEXT("SCLook"),Param(TEXT("BankLook"))},{TEXT("SCSide"),Param(TEXT("BankSide"))},
                 {TEXT("SCRise"),Param(TEXT("BankRise"))},{TEXT("SCShip"),Param(TEXT("ShipCenter"))},{TEXT("SCForward"),Param(TEXT("ShipHeading"))},{TEXT("SCWeight"),G.Scalar(TEXT("BankWeight"),0.f)}},-300,1760);
            G.Link(MP_EmissiveColor,Reflection);
        }
        else if (Eyes)
        {
            // Broad shop-window returns on the wet lens. Anchor in reflection space
            // for parallax through dialogue turns, and attenuate at grazing angles.
            auto* LensNormal=G.New<UMaterialExpressionPixelNormalWS>();
            auto* Observer=G.New<UMaterialExpressionCameraPositionWS>();
            auto* Glint=G.Formula(TEXT("Shop reflections in tear film"),CMOT_Float3,
                TEXT("float3 v=normalize(SCEye-SCP);float3 n=normalize(SCN);float3 r=reflect(-v,n);")
                TEXT("float up=r.z;float3 right=normalize(float3(v.y,-v.x,.00001));")
                TEXT("float a=dot(r,right);float2 q=float2(a+.281,up-.219);")
                TEXT("float2 b=float2(a-.494,up-.129);float fade=smoothstep(.723,.925,dot(n,v));")
                TEXT("float primary=exp(-dot(q*q,float2(168.,311.)));float other=exp(-dot(b*b,float2(633.,112.)));")
                TEXT("float sky=smoothstep(.022,.61,up);float arc=exp(-225.*(up-.187)*(up-.187));")
                TEXT("float3 glaze=float3(.040,.053,.077)*sky+float3(.839,.722,.598)*primary+float3(.319,.445,.562)*other;")
                TEXT("glaze+=float3(.063,.039,.023)*arc*(.3+.7*saturate(.35+sin(25.*a)*.52));")
                TEXT("return fade*lerp(3.91,.817,SCNight)*glaze;"),
                {{TEXT("SCN"),LensNormal},{TEXT("SCEye"),Observer},{TEXT("SCP"),P},{TEXT("SCNight"),Night}});
            G.Link(MP_EmissiveColor,Glint);
        }
        else if (Drawing)
        {
            // Soft bounce from the facial planes and a restrained edge highlight.
            // The main direct, indirect, occlusion and rain response remains lit.
            auto* FaceNormal=G.New<UMaterialExpressionPixelNormalWS>();
            auto* Eye=G.New<UMaterialExpressionCameraPositionWS>();
            G.Link(MP_Specular,G.Formula(TEXT("Painted fabric and porcelain"),CMOT_Float1,TEXT("return .288+.177*smoothstep(.411,.45,SCA)-.237*smoothstep(.59,.74,SCA)+.309*smoothstep(.91,.96,SCA);"),{{TEXT("SCA"),V,4}}));
            auto* Penumbra=G.Formula(TEXT("Fringe bounce and dye rim"),CMOT_Float3,
                TEXT("float3 v=normalize(SCEye-SCP);float3 n=normalize(SCN);float skin=smoothstep(.68,.74,SCA); float eye=smoothstep(.88,.916,SCA);")
                TEXT("float strand=smoothstep(.122,.198,SCA)*(1.-smoothstep(.298,.4,SCA));float rim=pow(1.-saturate(abs(dot(v,n))),3.21);")
                TEXT("float3 light=normalize(float3(-.61,-.587,.816));float r=saturate(dot(n,light)*.59+.46);")
                TEXT("float3 fill=float3(.867,.89,1.064)*lerp(.106,.64,skin)+float3(.219,.296,.447)*eye;")
                TEXT("float3 dyed=SCInk*fill*lerp(1.41,.157,SCNight);")
                TEXT("float3 thread=(.118+.489*strand)*float3(.639,.701,.97)*rim*r;")
                TEXT("return dyed+thread*lerp(1.27,.212,SCNight);"),
                {{TEXT("SCInk"),Pigment},{TEXT("SCA"),V,4},{TEXT("SCN"),FaceNormal},{TEXT("SCEye"),Eye},{TEXT("SCP"),P},{TEXT("SCNight"),Night}});
            G.Link(MP_EmissiveColor,Penumbra);
        }
        else if (Machine)
        {
            G.Link(MP_EmissiveColor,G.Formula(TEXT("V01 running light"),CMOT_Float3,
                TEXT("return SCPigment*SCGlow*saturate(SCA)*lerp(3.14,1.,SCNight)*(.938+.062*sin(2.87*SCT));"),
                {{TEXT("SCPigment"),Pigment},{TEXT("SCGlow"),LightGain},{TEXT("SCA"),V,4},{TEXT("SCNight"),Night},{TEXT("SCT"),T}}));
        }
        else if (Bays)
        {
            auto* Eye=G.New<UMaterialExpressionCameraPositionWS>();
            auto* Room=G.Formula(TEXT("Interior exposure behind insulated glass"),CMOT_Float3,
                TEXT("float3 t=pow(max(.001,SCV),1.7);float dim=saturate(SCNight);float2 p=frac(SCUV);")
                TEXT("float3 flux=SCPhoto*(.621+1.94*SCPhoto*SCPhoto);")
                TEXT("float farView=smoothstep(4300.,26800.,length(SCP-SCEye));")
                TEXT("float x=min(p.x,1.-p.x);float y=min(p.y,1.-p.y);float aperture=smoothstep(.0,.062,min(x,y));")
                TEXT("float reveal=(.47+.53*smoothstep(.0,.33,SCB.z))*(.636+.364*aperture);")
                TEXT("float shade=lerp(.87,1.,p.y)*reveal;float lamps=SCA*SCA*(.88+.73*farView);")
                TEXT("float3 bounce=float3(.29,.47,.77)*(.00143+.0011*p.y+.0006*sin(SCP.z*.0032));")
                TEXT("float3 lit=flux*t*(lamps+.0044)*SCGlow;")
                TEXT("return lerp((.158+.243*SCA)*flux*t,lit+bounce*reveal,dim)*shade;"),
                {{TEXT("SCUV"),UV},{TEXT("SCB"),BayUV},{TEXT("SCV"),V},{TEXT("SCA"),V,4},{TEXT("SCPhoto"),Color},
                    {TEXT("SCP"),P},{TEXT("SCEye"),Eye},{TEXT("SCGlow"),LightGain},{TEXT("SCNight"),Night}});
            G.Link(MP_EmissiveColor,Room);
        }
        else if (Kind==TEXT("guestroom"))
        {
            // Project rays through the timber sash to a room behind the glass. The
            // coarser silhouette is preserved for a view across the river. The
            // occupied interiors at pedestrian level are modelled separately.
            auto* Eye=G.New<UMaterialExpressionCameraPositionWS>();
            auto* Facing=G.New<UMaterialExpressionPixelNormalWS>();
            auto* Lodging=G.Formula(TEXT("Warm bays, curtains and transom"),CMOT_Float3,
                TEXT("float2 cell=floor(SCUV);float2 p=frac(SCUV);")
                TEXT("float3 r=frac(cell.xyx*float3(.1031,.103,.0973));r+=dot(r,r.yzx+33.33);float3 h=frac((r.xxy+r.yxx)*r.zyx);")
                TEXT("float3 v=SCP-SCEye;float face=max(.12,-dot(v,SCN));float3 along=float3(-SCN.y,SCN.x,0.);")
                TEXT("float2 drift=float2(dot(v,along)*.861,v.z)/face;float2 ray=clamp(drift,-8.,8.);")
                TEXT("float2 travel=abs(step(0.,ray)-p)/max(float2(.0001,.0001),abs(ray));")
                TEXT("float depth=.87+.67*h.z;float t=min(depth,min(travel.x,travel.y));float2 q=saturate(p+t*ray);")
                TEXT("float u=travel.x<min(travel.y,depth)?t/depth:q.x;")
                TEXT("float flat=1.-smoothstep(.913,.999,q.y);float shelf=smoothstep(.05,.18,q.y)*(1.-smoothstep(.356,.453,q.y));")
                TEXT("float edges=1.-smoothstep(.398,.51,abs(u-.5));float drape=1.-.456*smoothstep(.74,.94,h.z)*(.5+.5*sin(u*63.));")
                TEXT("float ribs=1.-.631*(1.-smoothstep(.008,.053,abs(frac((u+.39*h.z)*4.)-.5)));")
                TEXT("float transom=1.-.769*(1.-smoothstep(.019,.037,abs(q.y-.81)));")
                TEXT("float fixture=exp(-81.*(u-.24-.52*h.y)*(u-.24-.52*h.y)-144.*(q.y-.793)*(q.y-.793));")
                TEXT("float cove=exp(-3025.*(q.y-.956)*(q.y-.956))*step(.43,h.z);")
                TEXT("float pane=.39+.42*edges+.22*q.y;float linen=1.-.36*(1.-smoothstep(.022,.16,p.x))-.34*smoothstep(.8,.99,p.x);")
                TEXT("float d=1.-.737*shelf*step(.532,h.x)*smoothstep(.04,.23,u);")
                TEXT("float ceiling=lerp(.61,1.,flat);float slab=lerp(1.,.53,step(travel.y,min(travel.x,depth)));")
                TEXT("float field=lerp(.33,1.,smoothstep(0.,.52,t));")
                TEXT("float value=(pane*d*ribs*transom*drape*ceiling*linen*field*slab+.254)*.795;")
                TEXT("value+=1.94*fixture+.916*cove;float distal=smoothstep(6500.,43000.,length(v));")
                TEXT("value=lerp(value,.751,distal*.62);float exposure=lerp(.047,1.,saturate(SCNight));")
                TEXT("float occ=smoothstep(.098,.353,SCA);float3 hue=lerp(float3(.886,.714,.606),float3(1.,.939,.813),occ);")
                TEXT("float cool=step(.039,SCPigment.b-SCPigment.r);value*=lerp(.618,1.13+.88*cool,occ);")
                TEXT("return SCPigment*SCGlow*exposure*hue*SCA*(1.+1.829*distal)*value;"),
                {{TEXT("SCUV"),UV},{TEXT("SCA"),V,4},{TEXT("SCPigment"),Pigment},{TEXT("SCN"),Facing},{TEXT("SCP"),P},{TEXT("SCEye"),Eye},
                 {TEXT("SCGlow"),LightGain},{TEXT("SCNight"),Night}});
            G.Link(MP_EmissiveColor,Lodging);
        }
        else if (Towers)
        {
            auto* Eye=G.New<UMaterialExpressionCameraPositionWS>();
            auto* Offices=G.Formula(TEXT("Rooms behind the river"),CMOT_Float3,
                TEXT("float3 view=SCP-SCEye;float dist=length(view);float bank=smoothstep(26300.,95800.,dist);")
                TEXT("float facadeStyle=smoothstep(.43,.52,SCA);float salt=floor(SCA*255.+.5);float2 bay=floor(SCUV);")
                TEXT("float2 cell=frac(SCUV);float2 pixel=min(float2(.17,.17),fwidth(SCUV)*.412);")
                TEXT("float scale=1.+floor(facadeStyle*(.713+frac(salt*.217)*2.71));")
                TEXT("float2 key=float2(floor((bay.x+floor(frac(.418*salt)*4.))/scale),bay.y);")
                TEXT("float3 r=frac(float3(key.x,key.y,salt)*float3(.1031,.103,.0973));r+=dot(r,r.yzx+33.33);float3 h=frac((r.xxy+r.yxx)*r.zyx);")
                TEXT("float3 k=frac(float3(bay.x,bay.y,salt)*float3(.0912,.1193,.1041));k+=dot(k,k.zxy+29.69);float3 room=frac((k.xzx+k.yxx)*k.yzx);")
                TEXT("float floorBias=frac(45.313*frac((bay.y+salt)*.07891)+.134);")
                TEXT("float activity=.106+.142*frac(salt*.317)+facadeStyle*(.031+.219*step(.73,floorBias)-.085*step(floorBias,.32));")
                TEXT("float hit=step(h.x,activity)*(1.-step(.931,room.z));float shutter=lerp(.031,.497,room.y*room.y);")
                TEXT("float2 extent=lerp(float2(.342,.325),float2(.461,.395),facadeStyle);")
                TEXT("float2 blur=.023+pixel;float2 f=smoothstep(extent-blur,extent+blur,abs(cell-.5));float w=(1.-f.x)*(1.-f.y);")
                TEXT("float interior=frac(salt*.412);float divider=lerp(.32,.58,interior);float2 q=float2(cell.x,1.-cell.y);")
                TEXT("float jamb=smoothstep(.003,.041+pixel.x,abs(cell.x-divider));float transom=smoothstep(.003,.033+pixel.y,abs(q.y-.697));")
                TEXT("float trim=lerp(.31,1.,jamb)*lerp(.45,1.,transom);float curtain=step(.5,room.z);")
                TEXT("float linen=lerp(1.,.39+.61*smoothstep(.13,.243+shutter,q.x),curtain);")
                TEXT("float warm=frac(salt*.141);float blind=smoothstep(shutter-.048,shutter+.074+pixel.y,cell.y);")
                TEXT("float led=1.-smoothstep(.027,.094+pixel.y,abs(q.y-.754));float lamp=exp(-39.*(q.x-.61)*(q.x-.61)-57.*(q.y-.61)*(q.y-.61));")
                TEXT("float desk=1.-.734*(1.-smoothstep(.09,.34,q.y))*step(.397,room.y);")
                TEXT("float pupil=(.476+.654*q.y+1.97*led*room.x+.88*lamp)*trim*linen*desk*lerp(.21,1.,blind);")
                TEXT("float shade=lerp(pupil,.611,bank*.51);float3 col=lerp(float3(1.,.627,.274),float3(.575,.727,1.),smoothstep(.236,.92,h.y*.83+warm*.19+facadeStyle*.084));")
                TEXT("float occ=lerp(.03,1.,room.x*.47+h.z*.53);float light=hit*(.021+.537*occ*occ)*w*shade*(.831+.372*facadeStyle+.36*bank);")
                TEXT("float sill=1.-smoothstep(.018,.059+pixel.y,abs(cell.y-.935));")
                TEXT("float amount=smoothstep(.649,.98,frac(salt*.623))*facadeStyle;float corner=1.-smoothstep(.019,.066+pixel.x,cell.x);")
                TEXT("float band=sill*amount*(.017+.047*floorBias)+.016*corner*step(.787,interior);")
                TEXT("float neon=sin(SCP.z*.00078+salt);float3 wash=lerp(float3(.27,.578,.794),float3(1.,.619,.318),.5+.5*neon);")
                TEXT("float refuge=step(.946,floorBias)*facadeStyle*step(.41,warm);")
                TEXT("float3 city=lerp(float3(.31,.49,.73),wash,.29)*(.001117+.0025*h.z+.00141*room.z);")
                TEXT("float3 spill=city*(.789+.19*neon)*((1.-w)*1.13+w*.774);")
                TEXT("float3 fixture=float3(.786,.865,1.)*(.00177+.102*led*trim)*w*refuge;")
                TEXT("return (col*light+wash*band*.61+spill+fixture)*SCGlow*lerp(.016,1.,saturate(SCNight))*step(.02,SCA);"),
                {{TEXT("SCUV"),UV},{TEXT("SCA"),V,4},{TEXT("SCNight"),Night},{TEXT("SCP"),P},{TEXT("SCEye"),Eye},{TEXT("SCGlow"),LightGain}});
            if (Kind==TEXT("lightwall"))
            {
                // Real bay widths and slab elevations, but original, slowly travelling patterns.
                // Do not reuse the commercial messages on the reference buildings.
                FNode* Vivid=G.Formula(TEXT("Riverside curtain wall"),CMOT_Float3,
                   TEXT("float2 f=abs(frac(SCUV)-.5);float2 uv=SCUV;float em=smoothstep(.0,1.,SCNight);")
                   TEXT("float speck=frac(sin(dot(floor(uv),float2(18.849,36.756)))*4487.377);")
                   TEXT("float vertical=1.-smoothstep(.36,.496,f.x);float horizontal=1.-smoothstep(.338,.49,f.y);")
                   TEXT("float fade=.47+.53*vertical*horizontal;float3 p=SCP*.01;")
                   TEXT("float wide=sin(p.x*.064+p.z*.016+SCT*.218);float b=sin(.129*p.z+.749*wide-.307*SCT);")
                   TEXT("float rise=smoothstep(59.,150.,p.z);float pulse=.93+.07*sin(6.7*b+wide-.81*SCT);")
                   TEXT("float3 blue=lerp(float3(.006,.463,.87),float3(.029,.731,.918),smoothstep(-.4,.68,b));")
                   TEXT("float3 low=lerp(float3(.608,.039,.277),float3(.023,.394,.63),smoothstep(29.,73.,p.z+wide*14.));")
                   TEXT("float3 rain=lerp(low,blue,rise);float3 col=lerp(rain,blue,smoothstep(.26,.52,SCA));")
                   TEXT("float ribbon=1.-smoothstep(.17,.67,abs(b-.34*sin(wide*2.1)));")
                   TEXT("col+=float3(.126,.31,.371)*ribbon*(1.-.731*step(.5,SCA));")
                   TEXT("float base=smoothstep(24.,56.,p.z)*(1.-smoothstep(164.,188.,p.z));")
                   TEXT("float power=SCGlow*em*em*base*fade*(.82+.18*speck)*pulse;return col*power+.26*SCO;"),
                   {{TEXT("SCUV"),UV},{TEXT("SCA"),V,4},{TEXT("SCNight"),Night},{TEXT("SCP"),P},
                      {TEXT("SCT"),T},{TEXT("SCGlow"),LightGain},{TEXT("SCO"),Offices}});
                G.Link(MP_EmissiveColor,Vivid);
            }
            else G.Link(MP_EmissiveColor,Offices);
        }
        else if (!Terrain)
        {
            // A real LED strip is much narrower than a pixel in the long lens.
            // Preserve some of its integrated radiance when the strip is subpixel.
            const bool Pier=Kind==TEXT("pier");
            const bool Girder=Kind==TEXT("girder");
            const bool Courtyard=Kind==TEXT("courtyard");
            const bool TownLight=Courtyard || Light || Kind==TEXT("sign") || Kind==TEXT("surface") || Pier || Girder;
            auto* Eye=TownLight?G.New<UMaterialExpressionCameraPositionWS>():nullptr;
            FString Code=TEXT("float watts=SCA*SCGlow*lerp(.025,1.,saturate(SCNight));");
            if (TownLight)
            {
                Code+=TEXT("float l=length(SCP-SCEye); float facade=(1.-smoothstep(4710.,9600.,SCP.y))*smoothstep(-2800.,-1870.,SCP.y);");
                if (Light) Code+=TEXT("watts*=1.+1.36*smoothstep(1940.,9800.,l)+5.19*smoothstep(5770.,42800.,l)+5.13*facade*smoothstep(6300.,26200.,l);");
                else Code+=TEXT("watts*=1.+(.63+facade*1.33)*smoothstep(3070.,11900.,l)+(.71+facade*2.74)*smoothstep(8900.,46700.,l);");
            }
            if (Girder)
            {
                // The upward flood is strongest at the toes of the diagonal braces.
                // Joint centre lines repeat every 16 m in the bridge frame.
                Code+=TEXT("float3 p=SCP*.01; float s=abs(frac((p.y+673.)/8.+.5)-.5)*8.;")
                    TEXT("float h=p.z-31.11+max(0.,-380.-p.y)*.008;float lamp=.52+.48*exp(-.173*s*s);")
                    TEXT("float u=.215+.91*exp(-.36*max(0.,h));float edge=1.-smoothstep(8.73,9.293,abs(p.x-202.926-.024672*p.y));")
                    TEXT("float face=.77+.23*cos(2.2*h+1.6*p.y);float below=.366+.634*smoothstep(-1.116,.09,h);")
                    TEXT("float top=smoothstep(7.63,10.4,h);float wash=lamp*u+.246*(1.-edge)*face+top*(.146+.175*lamp);")
                    TEXT("float hot=2.76*exp(-.772*s*s-.232*(h-.48)*(h-.48))*smoothstep(-.1,.65,h);")
                    TEXT("return SCPigment*watts*(wash+hot)*below*float3(.976,.312,1.016);");
            }
            else if (Pier)
            {
                Code+=TEXT("float x=.01*SCP.x-194.217; float2 q=float2(abs(x),.01*SCP.z);")
                      TEXT("float2 uv=(q-float2(2.963,12.103))/float2(5.08,6.373);uv.x-=.416*uv.y;")
                      TEXT("float wedge=exp(-dot(uv,uv)*1.86)*lerp(.391,1.,smoothstep(-1.5,2.,x));float pier=1.-smoothstep(8.4,12.,abs(.01*SCP.y+353.));")
                      TEXT("float scatter=.017*exp(-.067*max(0.,q.y-6.4));")
                      TEXT("float up=smoothstep(33.,67.,q.y)*(1.-smoothstep(77.,124.,q.y));float power=(.0015+1.383*wedge*pier+.497*scatter+.101*up)*saturate(SCNight);")
                      TEXT("return SCPigment*(watts*.0119*float3(.852,.351,.663)+power*float3(.917,1.19,1.278));");
            }
            else if (Courtyard)
                Code+=TEXT("float radius=length(SCP-SCEye);float hot=1.-smoothstep(3100.,16900.,radius);return SCPigment*watts*float3(1.17,.424,.127)*(.223+.706*hot);");
            else if (Light || Kind==TEXT("sign") || Kind==TEXT("surface"))
            {
                Code+=TEXT("float d=smoothstep(4310.,19400.,l)*facade;")
                    TEXT("float row=smoothstep(410.,1310.,SCP.z)*(1.-smoothstep(4750.,6700.,SCP.z));")
                    TEXT("float amber=smoothstep(.031,.225,SCPigment.r-SCPigment.b);")
                    TEXT("float3 tint=float3(1.189,1.367,.753);float edge=d*amber*row;")
                    TEXT("float strip=smoothstep(1.91,3.43,SCGlow);")
                    TEXT("float top=smoothstep(3290.,3970.,SCP.z)*(1.-smoothstep(4910.,5830.,SCP.z));")
                    TEXT("float cool=saturate(2.76*(SCPigment.b-SCPigment.r)+.59*SCPigment.b);")
                    TEXT("float arcade=smoothstep(-440.,-121.,SCP.z)*(1.-smoothstep(463.,778.,SCP.z));")
                    TEXT("float under=1.-smoothstep(-396.,-102.,SCP.z);watts*=1.+cool*(.88*top+1.53*arcade+1.634*under)*smoothstep(2380.,16130.,l);")
                    TEXT("float3 gain=lerp(float3(1.,1.,1.),tint*(1.+.839*strip),edge);")
                    TEXT("float extra=smoothstep(7840.,27100.,l)*facade;")
                    TEXT("float vitrine=(1.-smoothstep(525.,1050.,SCP.z))*smoothstep(-65.,225.,SCP.z);")
                    TEXT("return SCPigment*watts*gain*(1.+extra*vitrine*(.385+.718*strip));");
            }
            else Code+=TEXT("return SCPigment*watts;");
            auto* E=G.Formula(TEXT("Paper, neon and interiors"),CMOT_Float3,Code,
                {{TEXT("SCPigment"),Pigment},{TEXT("SCGlow"),LightGain},{TEXT("SCNight"),Night},{TEXT("SCA"),V,4},{TEXT("SCP"),TownLight?P:nullptr},{TEXT("SCEye"),Eye}});
            G.Link(MP_EmissiveColor,E);
        }
    }
    M->PostEditChange();
    if (!SaveAsset(M)) return nullptr;
    Masters.Add(Key,M);
    return M;
}


UMaterialInterface* FSite::GetInstance(const FObj& S)
{
    const FString Id=Str(S,TEXT("name"));
    const FString Package=TEXT("/Game/ShanCheng/Materials/MI_")+Id;
    const FString Base=Str(S,TEXT("base")),Normal=Str(S,TEXT("normal")),ARM=Str(S,TEXT("arm"));
    UTexture2D* C=GetTexture(Base,0);
    UTexture2D* N=GetTexture(Normal,1,Flag(S,TEXT("gl")));
    UTexture2D* A=GetTexture(ARM,Str(S,TEXT("kind"))==TEXT("pedestrian")?3:2);
    if ((!Base.IsEmpty() && !C) || (!Normal.IsEmpty() && !N) || (!ARM.IsEmpty() && !A)) return nullptr;
    UMaterial* Master=GetMaster(S,C,N,A);
    if (!Master) return nullptr;
    const FString Stamp=Cache/(Id+TEXT(".material"));
    FString State,Previous;
    auto Writer=TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&State);
    FJsonSerializer::Serialize(S.ToSharedRef(),Writer);
    if (!ForceMats && FFileHelper::LoadFileToString(Previous,*Stamp) && State==Previous)
    {
        if (auto* Old=Existing<UMaterialInstanceConstant>(Package); Old && Old->GetMaterial()==Master) return Old;
    }
    auto* MI=MakeAsset<UMaterialInstanceConstant>(Package);
    MI->SetParentEditorOnly(Master,false);
    auto Scalar=[MI](const TCHAR* Name,float Value) { MI->SetScalarParameterValueEditorOnly(FMaterialParameterInfo(FName(Name)),Value); };
    Scalar(TEXT("Glow"),Num(S,TEXT("glow")));
    Scalar(TEXT("Gain"),Num(S,TEXT("strength"),1.f));
    Scalar(TEXT("Rough"),Num(S,TEXT("rough"),.65f));
    Scalar(TEXT("Metal"),Num(S,TEXT("metal")));
    if (C) MI->SetTextureParameterValueEditorOnly(FMaterialParameterInfo(FName(TEXT("Pigment"))),C);
    if (N) MI->SetTextureParameterValueEditorOnly(FMaterialParameterInfo(FName(TEXT("Relief"))),N);
    if (A) MI->SetTextureParameterValueEditorOnly(FMaterialParameterInfo(FName(TEXT("OcclusionRoughMetal"))),A);
    MI->PostEditChange();
    if (!SaveAsset(MI)) return nullptr;
    FFileHelper::SaveStringToFile(State,*Stamp);
    return MI;
}
bool FSite::InitMaterials()
{
    if (!InitCollection()) return false;
    // A shallow projection for the tight core of contact occlusion. These
    // supplement (and never replace) virtual shadows under tyres and soles.
    for (int32 Type=0;Type<2;++Type)
    {
        const FString Package=Type?TEXT("/Game/ShanCheng/Materials/M_SoleOcclusion"):TEXT("/Game/ShanCheng/Materials/M_ChassisOcclusion");
        if (!ForceMats && Existing<UMaterial>(Package)) continue;
        UMaterial* M=MakeAsset<UMaterial>(Package);
        M->PreEditChange(nullptr);
        M->MaterialDomain=MD_DeferredDecal;
        M->BlendMode=BLEND_Translucent;
        M->SetShadingModel(MSM_DefaultLit);
        FGraph G{M,Weather};
        auto* UV=G.New<UMaterialExpressionTextureCoordinate>();
        FString Falloff=TEXT("float2 q=abs(SCUV-.5)*2.;");
        if (Type)
        {
            Falloff+=TEXT("float s=q.y*q.y+.85*q.x*q.x;return .596*(1.-smoothstep(.039,.986,s));");
        }
        else
        {
            Falloff+=TEXT("float2 m=1.-smoothstep(float2(.393,.437),float2(.932,.969),q);")
                TEXT("float2 d=q-float2(.548,.528);float tread=exp(-dot(d*d,float2(81.,184.)));")
                TEXT("float body=.674*m.x*m.y;return min(.954,body+.53*tread);");
        }
        G.Link(MP_BaseColor,G.Formula(TEXT("Indirect light extinction"),CMOT_Float3,TEXT("return float3(.0054,.00496,.0054);"),{}));
        G.Link(MP_Roughness,G.Scalar(TEXT("Occluded reflections"),.644f));
        G.Link(MP_Specular,G.Scalar(TEXT("Occluded specular"),.085f));
        G.Link(MP_Opacity,G.Formula(TEXT("Projected contact"),CMOT_Float1,Falloff,{{TEXT("SCUV"),UV}}));
        M->PostEditChange();
        if (!SaveAsset(M)) return false;
    }

    for (const auto& Entry : Source->GetArrayField(TEXT("materials")))
    {
        const FObj& Opt=Entry->AsObject();
        const FString Name=Str(Opt,TEXT("name"));
        UE_LOG(LogSCImport,Display,TEXT("SC Material %s"),*Name);
        UMaterialInterface* M=GetInstance(Opt);
        if (!M) return false;
        Materials.Add(Name,M);
    }
    const FValues* UI=nullptr;
    if (Source->TryGetArrayField(TEXT("ui"),UI))
    {
        for (const auto& Item:*UI)
        {
            auto* T=GetTexture(Item->AsString(),0,false,true);
            if (!T) return false;
            if (Source->HasField(TEXT("play")) && Source->GetObjectField(TEXT("play"))->HasField(TEXT("ui")))
            {
                auto UIData=Source->GetObjectField(TEXT("play"))->GetObjectField(TEXT("ui"));
                if (Str(UIData,TEXT("file"))==Item->AsString()) UIData->SetStringField(TEXT("asset"),T->GetPathName());
            }
            UE_LOG(LogSCImport,Display,TEXT("SC HUD %s"),*T->GetPathName());
        }
    }
    return true;
}
}

