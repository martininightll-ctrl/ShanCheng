#include "SCRiver.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "RHI.h"
#include "RenderUtils.h"

using namespace SCX;
namespace SCBasin
{
static int32 Setting(const TCHAR* Key,int32 Fallback=-1)
{
    auto* V=IConsoleManager::Get().FindConsoleVariable(Key);
    return V?V->GetInt():Fallback;
}
static float Settle(float Current,float Goal,float Rate,float Dt)
{
    return FMath::Abs(Goal-Current)<.0018f ? Goal : FMath::Lerp(Current,Goal,Blend(Dt,Rate));
}
struct SunPreset
{
    FRotator Direction;
    FLinearColor Key,Tint,Horizon;
    float Lux,Dome,Ev,Glow,Fog,Cloud,Radius;
};
static const SunPreset Times[]={
    {FRotator(-29.45,62,0), FLinearColor(.541f,.633f,.886f), FLinearColor(.839f,.898f,1.f),FLinearColor(.0217f,.0188f,.0229f),1.732f,1.262f,-.475f,1.f,.0254f,.315f,1.41f},
    {FRotator(-10.6,-173,0), FLinearColor(1.f,.79f,.585f), FLinearColor(.843f,.928f,1.f),FLinearColor(.47f,.58f,.68f),28.f,1.19f,-1.47f,.13f,.073f,.81f,1.32f},
    {FRotator(-37.1,82,0), FLinearColor(1.f,.951f,.841f), FLinearColor(.935f,.972f,1.f),FLinearColor(.586f,.694f,.787f),68.f,1.42f,-2.76f,.035f,.019f,.17f,.96f},
    {FRotator(-15.6,36,0), FLinearColor(1.f,.516f,.245f), FLinearColor(.83f,.894f,1.f),FLinearColor(.32f,.245f,.211f),19.8f,1.32f,-1.18f,.54f,.029f,.29f,1.07f}
};
static ULocalLightComponent* Build(AActor* Owner,Fixture& E)
{
    ULocalLightComponent* Light=nullptr;
    if (E.Kind==2)
    {
        auto* Rectangle=NewObject<URectLightComponent>(Owner);
        Rectangle->SetSourceWidth(FMath::Max(8.f,E.Width));
        Rectangle->SetSourceHeight(FMath::Max(6.f,E.Height));
        Rectangle->SetBarnDoorAngle(56.f);
        Rectangle->SetBarnDoorLength(26.f);
        Light=Rectangle;
    }
    else
    {
        UPointLightComponent* Point=nullptr;
        if (E.Kind==1)
        {
            auto* Spot=NewObject<USpotLightComponent>(Owner);
            Spot->SetInnerConeAngle(E.Inner);
            Spot->SetOuterConeAngle(E.Outer);
            Point=Spot;
        }
        else Point=NewObject<UPointLightComponent>(Owner);
        Point->SetSourceRadius(E.Size);
        Point->SetSoftSourceRadius(E.Size*1.15f);
        Light=Point;
    }
    Light->SetMobility(EComponentMobility::Movable);
    Light->SetVisibility(false);
    Light->SetWorldLocationAndRotation(E.P,E.Dir.Rotation());
    Light->SetIntensityUnits(ELightUnits::Lumens);
    Light->SetLightColor(E.Color,false);
    Light->SetAttenuationRadius(E.Radius);
    Light->SetIntensity(0.f);
    Light->SetCastShadows(E.Shadow);
    Light->SetAffectGlobalIllumination(true);
    Light->SetAffectReflection(true);
    Light->SetIndirectLightingIntensity(E.Always?2.04f:1.46f);
    Light->SetVolumetricScatteringIntensity(E.Always?.32f:E.Group==TEXT("Street")?.39f:.17f);
    Light->ContactShadowLengthInWS=true;
    Light->ContactShadowLength=E.Shadow?8.f:0.f;
    Light->RegisterComponent();
    return Light;
}
}
void FSCRiver::InitLighting()
{
    for (TActorIterator<ADirectionalLight> It(W);It;++It) Sun=Cast<UDirectionalLightComponent>(It->GetLightComponent());
    for (TActorIterator<ASkyLight> It(W);It;++It) Sky=It->GetLightComponent();
    for (TActorIterator<AExponentialHeightFog> It(W);It;++It) Fog=It->GetComponent();
    for (TActorIterator<APostProcessVolume> It(W);It;++It) if (It->bUnbound) Grade=*It;
    UMaterialParameterCollection* MPC=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/ShanCheng/Materials/MPC_Basin.MPC_Basin"));
    if (MPC) {Weather=W->GetParameterCollectionInstance(MPC);Keep.Add(MPC);}
    if (!(Sun && Sky && Fog && Grade && Weather))
    {
        UE_LOG(LogTemp,Error,TEXT("SC Lighting incomplete Sun=%d Sky=%d Fog=%d Grade=%d Weather=%d"),!!Sun,!!Sky,!!Fog,!!Grade,!!Weather);
    }
    const TCHAR* Cmd=FCommandLine::Get();
    FParse::Value(Cmd,TEXT("SCHour="),Hour);
    FParse::Value(Cmd,TEXT("SCWeather="),Climate);
    Hour=FMath::Clamp(Hour,0,3);Climate=FMath::Clamp(Climate,0,2);
    if (Grade)
    {
        auto& PP=Grade->Settings;
        PP.bOverride_LumenDiffuseColorBoost=true; PP.LumenDiffuseColorBoost=1.314f;
        FParse::Value(Cmd,TEXT("SCBounce="),PP.LumenDiffuseColorBoost);
        PP.bOverride_LocalExposureHighlightContrastScale=true; PP.LocalExposureHighlightContrastScale=.744f;
        PP.bOverride_LocalExposureShadowContrastScale=true; PP.LocalExposureShadowContrastScale=.673f;
        PP.bOverride_LocalExposureDetailStrength=true; PP.LocalExposureDetailStrength=1.063f;
        PP.bOverride_FilmToe=true; PP.FilmToe=.475f;
        PP.bOverride_ColorGamma=true; PP.ColorGamma=FVector4(1.,1.,1.,1.022);
        if (FParse::Param(Cmd,TEXT("SCNoGI")))
        {
            PP.bOverride_DynamicGlobalIlluminationMethod=true;
            PP.DynamicGlobalIlluminationMethod=EDynamicGlobalIlluminationMethod::None;
        }
        if (FParse::Param(Cmd,TEXT("SCNoReflections")))
        {
            PP.bOverride_ReflectionMethod=true;
            PP.ReflectionMethod=EReflectionMethod::None;
        }
        FParse::Value(Cmd,TEXT("SCGather="),PP.LumenFinalGatherQuality);
        FParse::Value(Cmd,TEXT("SCReflection="),PP.LumenReflectionQuality);
        FParse::Value(Cmd,TEXT("SCLumenDetail="),PP.LumenSceneDetail);
    }
    AActor* Sources=W->SpawnActor<AActor>();
    if (!Sources) return;
    for (const auto& V:Items(Data,TEXT("lights")))
    {
        const Obj Spec=V->AsObject();
        auto& E=Lamps.AddDefaulted_GetRef();
        E.P=Pos(Spec);
        const FVector C=Triple(Items(Spec,TEXT("c")),1.);
        E.Color=FLinearColor::FromSRGBColor(FColor((uint8)C.X,(uint8)C.Y,(uint8)C.Z,255));
        E.Radius=Number(Spec,TEXT("radius"),5.)*100.;
        E.Size=Number(Spec,TEXT("source"),.05)*100.;
        E.Group=Str(Spec,TEXT("group"));
        E.Kind=Str(Spec,TEXT("type"))==TEXT("rect")?2:Str(Spec,TEXT("type"))==TEXT("spot")?1:0;
        E.Inner=Number(Spec,TEXT("inner")); E.Outer=Number(Spec,TEXT("outer"));
        if (!Items(Spec,TEXT("aim")).IsEmpty()) E.Dir=(Pos(Spec,TEXT("aim"))-E.P).GetSafeNormal();
        E.Shadow=Flag(Spec,TEXT("shadow"));
        E.Always=E.Group==TEXT("Tunnel") || E.Group==TEXT("Arch") || E.Group==TEXT("Hall") || E.Group==TEXT("Retail") || E.Group==TEXT("Kitchen") || E.Group==TEXT("Arcade");
        const List& Size=Items(Spec,TEXT("size"));
        if (Size.Num()>=2) {E.Width=Size[0]->AsNumber()*100.;E.Height=Size[1]->AsNumber()*100.;}
        E.Priority=E.Shadow?2.58f:E.Group==TEXT("Tower")?.79f:E.Group==TEXT("Hills")?.693f:E.Always?1.26f:1.f;
        // Normalize the survey fixture flux to the manual exposure used for dawn to blue hour.
        float Correction=(E.Group==TEXT("Street") || E.Group==TEXT("Walk"))?.31f:E.Group==TEXT("Tunnel")?.42f:E.Kind==0?.57f:E.Kind==2?.46f:.352f;
        if (E.Group==TEXT("Arch") && E.P.Z>400.) Correction*=2.34f;
        if (E.Group==TEXT("Tower") && E.P.Z>3000.) Correction*=1.84f;
        if (E.Group==TEXT("Quay") && E.P.Z<-40.) Correction*=2.19f;
        if (E.Group==TEXT("Arcade") || E.Group==TEXT("Cang")) Correction*=1.33f;
        if (E.Group==TEXT("Town")) Correction*=1.22f;
        E.Power=Number(Spec,TEXT("lm"))*Correction;
        E.Light=SCBasin::Build(Sources,E);
    }
    InspectLight();
}
void FSCRiver::SetWeather(float Dt,bool Immediate)
{
    using namespace SCBasin;
    if (!Sun || !Sky || !Grade || !Fog) return;
    const SunPreset& Target=Times[Hour];
    const float N=Target.Glow,R=Climate==1?1.f:0.f,U=Climate==2?0.f:Climate==1?.986f:.765f;
    const float Smog=FMath::Min(1.f,Target.Cloud+.331f*R);
    const float Cloud=1.f-Rain*.55f;
    const float Directional=Target.Lux*Cloud;
    if (!Immediate && Night==N && Rain==R && Wet==U && Haze==Smog && FMath::IsNearlyEqual(SunWeight,Directional,.0025f) && LastLight==Hour)
        return;
    auto& PP=Grade->Settings;
    if (Immediate) {Night=N; Rain=R; Wet=U; Haze=Smog;SunWeight=Directional;}
    else
    {
        Night=Settle(Night,N,1.37f,Dt);Rain=Settle(Rain,R,1.54f,Dt);Wet=Settle(Wet,U,.79f,Dt);
        Haze=Settle(Haze,Smog,.96f,Dt); SunWeight=Settle(SunWeight,Directional,1.07f,Dt);
    }
    const float K=Immediate?1.f:Blend(Dt,1.44f);
    LastLight=Hour;
    if (Weather)
    {
        Weather->SetScalarParameterValue(TEXT("Night"),Night);
        Weather->SetScalarParameterValue(TEXT("Wetness"),Wet);
        Weather->SetScalarParameterValue(TEXT("Rain"),Rain);
        Weather->SetScalarParameterValue(TEXT("Wind"),.27f+.57f*Rain);
    }
    Sun->SetWorldRotation(FQuat::Slerp(Sun->GetComponentQuat(),Target.Direction.Quaternion(),K));
    Sun->SetLightColor(FMath::Lerp(Sun->GetLightColor(),Target.Key,K),false);
    Sun->SetIntensity(SunWeight);
    Sun->SetLightSourceAngle(Target.Radius+Rain*(Hour==0?.29f:1.72f));
    const float Disk=(Hour==0?.00072f:Hour==1?.016f:.039f)*FMath::Square(1.f-Rain);
    Sun->SetAtmosphereSunDiskColorScale(FLinearColor(Disk,Disk,Disk));
    Sky->SetLightColor(FMath::Lerp(Sky->GetLightColor(),Target.Tint,K));
    Sky->SetIntensity(Target.Dome*(1.f+.23f*Rain));
    Fog->SetFogDensity(FMath::Lerp(Fog->FogDensity,Target.Fog+Rain*.0125f,K));
    Fog->SetFogHeightFalloff(.175f+Haze*.064f);
    Fog->SetSecondFogDensity(.009f+.044f*Haze);
    Fog->SetSecondFogHeightFalloff(.47f);
    Fog->SetSecondFogHeightOffset(-3.5f);
    Fog->SetFogInscatteringColor(FMath::Lerp(Fog->FogInscatteringLuminance,Target.Horizon,K));
    Fog->SetVolumetricFogScatteringDistribution(.46f);
    Fog->SetVolumetricFogExtinctionScale(.89f+Haze*.48f);
    Fog->SetStartDistance(500.f*(1.12f-Haze));
    Fog->SetFogMaxOpacity(.965f);
    const float DesiredBias=Target.Ev+Rain*.21f;
    PP.AutoExposureBias=FMath::Lerp(PP.AutoExposureBias,DesiredBias,K);
    PP.BloomIntensity=.232f+Night*.182f;
    PP.bOverride_ColorContrast=true;PP.ColorContrast=FVector4(1.,1.,1.,.984-.032*Haze);
    PP.bOverride_ColorSaturationShadows=true;PP.ColorSaturationShadows=FVector4(1.,1.,1.,.926);
    PP.bOverride_ColorGainShadows=true;PP.ColorGainShadows=FVector4(1.013,1.,1.002,1.043);
}
void FSCRiver::LocalLights(float Dt)
{
    // Update scores at 8 Hz. Keep existing sources for longer so they cannot flicker at a tie.
    LightTimer-=Dt;
    const FVector Eye=Frame.P;
    bool Jump=bFirst || Frame.bCut || FVector::DistSquared(Eye,LastEye)>FMath::Square(2220.);
    if (LightTimer<=0.f || Jump)
    {
        LightTimer=.121f; LastEye=Eye;
        const FVector Forward=Frame.R.Vector();
        const FVector Centre=PlayerFeet();
        // A long-lens, free or elevated camera must not use up its fixture budget
        // lighting objects near an off-screen protagonist.
        const bool Survey=FVector::DistSquared(Eye,Centre)>FMath::Square(3510.);
        const bool Remote=Survey && Eye.Y<-11000.;
        TArray<int32> Rank;
        Rank.Reserve(Lamps.Num());
        for (int32 I=0;I<Lamps.Num();++I)
        {
            auto& E=Lamps[I];E.Target=0.f;
            const float D=FVector::Dist(E.P,Eye);
            const float DP=Survey?D:FVector::Dist(E.P,Centre);
            const float Cost=Survey?D:FMath::Min(D,DP+180.f);
            const float Max=Survey?85000.f:12400.f+E.Radius*2.5f;
            if (Cost>Max) continue;
            const float Visibility=FMath::Clamp((float)FVector::DotProduct((E.P-Eye).GetSafeNormal(),Forward)+.55f,.23f,1.f);
            E.Score=E.Priority*Visibility*(E.Gain>.04f?1.19f:1.f)*(E.Radius+730.f)/(440.f+Cost);
            if (Survey)
            {
                const float Facing=FVector::DotProduct((E.P-Eye).GetSafeNormal(),Forward);
                const float InView=Ease((Facing-FMath::Cos(FMath::DegreesToRadians(Frame.Fov*.561f))+.092f)/.16f);
                const bool Foreground=E.Group==TEXT("Arch") || E.Group==TEXT("Lantern");
                const bool Public=E.Group==TEXT("Retail") || E.Group==TEXT("Kitchen") || E.Group==TEXT("Tower");
                E.Score*=.14f+.86f*InView;
                if (E.Group==TEXT("Hills") && Eye.Z>5500.) E.Score*=2.54f;
                E.Score*=Foreground?2.62f:Public?1.67f:E.Group==TEXT("Quay") && Remote?1.75f:.734f;
            }
            if (Cost<1080.f) E.Score+=3.8f;
            E.Distance=Cost;
            Rank.Add(I);
        }
        Rank.Sort([this](int32 A,int32 B){return Lamps[A].Score>Lamps[B].Score;});
        const bool Facade=Survey && Eye.Y<-4320.f && Eye.Y>-91900.f && Forward.Y>.437 && Eye.X>-31000.f && Eye.X<50000.f;
        const int32 Budget=Facade?108:Survey?94:58;
        int32 Count=0;
        if (Facade)
        {
            // Separate the river deck, road, entrances and upper promenade.
            // Otherwise 700+ sources compete by distance and the entire wharf
            // is black from the other bank. Limit duplicate lights in a bay.
            struct FStrip { int32 Left; double Gap; float Brightness; };
            FStrip Layers[]={{Remote?14:9,917.,.96f},{12,1282.,1.f},{9,1423.,1.f},{9,1544.,1.f},
                             {6,1511.,1.f},{8,1550.,1.f},{9,976.,1.f}};
            TArray<FVector,TInlineAllocator<16>> Seen[7];
            for (int32 I:Rank)
            {
                auto& E=Lamps[I];
                if (E.P.X<-2440. || E.P.X>22700.) continue;
                const float Cosine=FVector::DotProduct((E.P-Eye).GetSafeNormal(),Forward);
                if (Cosine<FMath::Cos(FMath::DegreesToRadians(Frame.Fov*.689f))) continue;
                const int32 L=E.Group==TEXT("Quay") && E.P.Z<-120. ? 0 :
                    E.Group==TEXT("Street") && E.P.Y<0. ? 1 :
                    E.Group==TEXT("Cang") || (E.Group==TEXT("Retail") && E.P.Z>3600.) ? 2 :
                    E.Group==TEXT("Town") ? 3 : E.Group==TEXT("Tower") ? 4 :
                    E.Group==TEXT("Arcade") ? 5 : E.Group==TEXT("Arch") && E.P.Y<750. ? 6 : INDEX_NONE;
                if (L<0 || Layers[L].Left<1) continue;
                bool Close=false;
                for (const FVector& Existing:Seen[L])
                    if (FVector::DistSquared(Existing,E.P)<FMath::Square(Layers[L].Gap)) {Close=true;break;}
                if (Close) continue;
                E.Target=Layers[L].Brightness;
                Seen[L].Add(E.P);
                --Layers[L].Left;
                ++Count;
            }
        }
        // Background lamps use the same budget. Oblique office and roof
        // views need pools on the actual roads, even if their closest bright
        // sources are a chandelier or a string of lamps at the water.
        if ((Survey && !Remote) || Eye.Z>6600.)
        {
            int32 Extra=Facade?5:Eye.Z>6500.?17:5;
            for (int32 I:Rank)
            {
                if (Extra<=0) break;
                auto& E=Lamps[I];
                if (E.Group!=TEXT("Hills") || E.Target>0.f || E.Distance>34900.f) continue;
                const float Cosine=FVector::DotProduct((E.P-Eye).GetSafeNormal(),Forward);
                if (Cosine<FMath::Cos(FMath::DegreesToRadians(Frame.Fov*.69f))) continue;
                E.Target=1.f;
                --Extra;++Count;
            }
        }
        const int32 Remaining=Budget-Count;
        int32 Order=0;
        for (int32 I:Rank)
        {
            if (Order>=Remaining) break;
            auto& E=Lamps[I];
            if (E.Target>0.f) continue;
            const float Falloff=Survey?1.f:1.f-Ease((E.Distance-8200.f)/(4200.f+2.5f*E.Radius));
            E.Target=Falloff*(1.f-.82f*Ease((Order-Remaining*.73f)/(Remaining*.28f)));
            ++Order;
        }
    }
    Lit=0;
    for (auto& E:Lamps)
    {
        if (E.Target<=0.f && E.Gain<=0.f) continue;
        E.Gain=Jump?E.Target:SCBasin::Settle(E.Gain,E.Target,6.58f,Dt);
        const float Scale=E.Group==TEXT("Tunnel")?1.f:E.Always?.54f+.46f*Night:Ease(FMath::Min(1.f,Night*1.31f));
        const float Flux=E.Gain*E.Power*Scale;
        if (Flux<.15f)
        {
            if (E.Light->IsVisible()) E.Light->SetVisibility(false);
            E.Lumens=-1.f;continue;
        }
        if (E.Shadow)
        {
            // Keep contact and full VSM on local luminaires. Use hysteresis while walking.
            const bool Local=E.Distance < E.Radius*(E.Light->CastShadows?2.07f:1.78f)+(E.Light->CastShadows?1160.f:970.f);
            if (Local!=E.Light->CastShadows) E.Light->SetCastShadows(Local);
        }
        if (FMath::Abs(Flux-E.Lumens)>FMath::Max(.032f,E.Power*.0015f))
        {
            E.Light->SetIntensity(Flux);E.Lumens=Flux;
        }
        if (!E.Light->IsVisible()) E.Light->SetVisibility(true);
        ++Lit;
    }
}
void FSCRiver::InspectLight() const
{
    using namespace SCBasin;
    UE_LOG(LogTemp,Display,TEXT("SC Lighting Device=%s RHI=%s RTcapable=%d RTactive=%d ShaderPlatform=%d MPC=%d realSky=%d"),
        *GRHIAdapterName,GDynamicRHI?GDynamicRHI->GetName():TEXT("None"),(int32)GRHISupportsRayTracing,(int32)IsRayTracingEnabled(),
        (int32)GMaxRHIShaderPlatform,!!Weather,Sky && Sky->IsRealTimeCaptureEnabled());
    for (auto* Key:{TEXT("r.DynamicGlobalIlluminationMethod"),TEXT("r.ReflectionMethod"),TEXT("r.RayTracing"),
        TEXT("r.Lumen.HardwareRayTracing"),TEXT("r.Lumen.DiffuseIndirect.Allow"),TEXT("r.Lumen.Reflections.Allow"),
        TEXT("r.Shadow.Virtual.Enable"),TEXT("r.Nanite"),TEXT("r.VolumetricFog"),TEXT("r.VolumetricCloud"),
        TEXT("sg.GlobalIlluminationQuality"),TEXT("sg.ReflectionQuality"),TEXT("sg.ShadowQuality"),TEXT("r.ScreenPercentage"),
        TEXT("r.AntiAliasingMethod"),TEXT("r.VSync"),TEXT("t.MaxFPS")})
        UE_LOG(LogTemp,Display,TEXT("SC Lighting %s=%d"),Key,Setting(Key));
    if (Grade)
    {
        const auto& P=Grade->Settings;
        UE_LOG(LogTemp,Display,TEXT("SC Lighting PP GI=%d reflection=%d surface=%.2f detail=%.2f gather=%.2f reflectionQuality=%.2f leak=%.4f lights=%d/%d"),
            (int32)P.DynamicGlobalIlluminationMethod.GetValue(),(int32)P.ReflectionMethod.GetValue(),P.LumenSceneLightingQuality,
            P.LumenSceneDetail,P.LumenFinalGatherQuality,P.LumenReflectionQuality,P.LumenSkylightLeaking,Lit,Lamps.Num());
    }
}

