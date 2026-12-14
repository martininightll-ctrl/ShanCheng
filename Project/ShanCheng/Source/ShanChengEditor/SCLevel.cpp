#include "SCImport.h"
#include "FileHelpers.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/CollisionProfile.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/WorldSettings.h"
#include "Materials/MaterialInterface.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "LandscapeProxy.h"
#include "LandscapeLayerInfoObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"

#include "Engine/ExponentialHeightFog.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/PostProcessVolume.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"

namespace SCBuild {
static void Label(AActor* A,const FString& Title,const FString& Folder)
{
    A->SetActorLabel(Title,false);
    A->SetFolderPath(FName(*Folder));
}
static void Surface(UStaticMeshComponent* Comp,UStaticMesh* Mesh,const FObj& Spec)
{
    const bool IsSolid=Flag(Spec,TEXT("collision"));
    const bool GI=Flag(Spec,TEXT("gi"),true);
    const FString Tag=Str(Spec,TEXT("tag"));
    const bool Dynamic=Tag.StartsWith(TEXT("Move_")) || Tag.StartsWith(TEXT("Vehicle_")) || Tag.StartsWith(TEXT("Ped_"));
    Comp->SetMobility(Dynamic ? EComponentMobility::Movable : EComponentMobility::Static);
    Comp->SetStaticMesh(Mesh);
    Comp->SetCollisionProfileName(IsSolid ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
    Comp->SetGenerateOverlapEvents(false);
    Comp->SetCanEverAffectNavigation(false);
    Comp->SetCastShadow(Flag(Spec,TEXT("shadow"),true));
    Comp->SetAffectDynamicIndirectLighting(GI);
    Comp->SetAffectDistanceFieldLighting(GI);
    Comp->SetVisibleInRayTracing(GI);
    if (!Tag.IsEmpty()) Comp->ComponentTags.Add(FName(*Tag));
    if (Num(Spec,TEXT("cull"))>0.f) Comp->SetCullDistance(Num(Spec,TEXT("cull"))*100.f);
}
bool FSite::AddGeometry(const FObj& Spec)
{
    const FString Name=Str(Spec,TEXT("name")),Group=Str(Spec,TEXT("group")),Tag=Str(Spec,TEXT("tag"));
    UStaticMesh* Mesh=Geometry.FindRef(Name);
    if (!Mesh) return false;
    const FValues& Instances=Spec->GetArrayField(TEXT("instances"));
    if (Instances.IsEmpty()) return true;
    AActor* A=nullptr;
    if (Instances.Num()==1 && Tag.IsEmpty())
    {
        const FTransform T=Xform(Instances[0]->AsArray());
        AStaticMeshActor* Single=World->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),T);
        if (!Single) return false;
        Surface(Single->GetStaticMeshComponent(),Mesh,Spec);
        Single->SetActorTransform(T);
        A=Single;
    }
    else
    {
        A=World->SpawnActor<AActor>();
        if (!A) return false;
        UInstancedStaticMeshComponent* ISM=NewObject<UInstancedStaticMeshComponent>(A,FName(*Name),RF_Transactional);
        A->SetRootComponent(ISM);
        A->AddInstanceComponent(ISM);
        Surface(ISM,Mesh,Spec);
        TArray<FTransform> Poses;
        Poses.Reserve(Instances.Num());
        for (const auto& Pose : Instances) Poses.Add(Xform(Pose->AsArray()));
        ISM->AddInstances(Poses,false,false,false);
        const float Cull=Num(Spec,TEXT("cull"))*100.f;
        if (Cull>0.f) ISM->SetCullDistances(FMath::RoundToInt(Cull*0.8f),FMath::RoundToInt(Cull));
        ISM->RegisterComponent();
        if (!Tag.IsEmpty()) A->Tags.Add(FName(*Tag));
    }
    Label(A,Name,TEXT("Site/")+Group);
    return true;
}
bool FSite::AddCollisions()
{
    const FValues& Boxes=Source->GetArrayField(TEXT("colliders"));
    AActor* Owner=nullptr;
    int32 I=0;
    for (const auto& Shape:Boxes)
    {
        if (I%64==0)
        {
            Owner=World->SpawnActor<AActor>();
            if (!Owner) return false;
            Label(Owner,FString::Printf(TEXT("Walk_Block_%03d"),I/64),TEXT("Site/Collision"));
            USceneComponent* Pivot=NewObject<USceneComponent>(Owner,TEXT("Pivot"),RF_Transactional);
            Owner->AddInstanceComponent(Pivot);
            Owner->SetRootComponent(Pivot);
            Pivot->SetMobility(EComponentMobility::Static);
            Pivot->RegisterComponent();
        }
        const FValues& V=Shape->AsArray();
        if (V.Num()<9) return false;
        UBoxComponent* Box=NewObject<UBoxComponent>(Owner,FName(*FString::Printf(TEXT("Footprint_%04d"),I)),RF_Transactional);
        Owner->AddInstanceComponent(Box);
        Box->SetupAttachment(Owner->GetRootComponent());
        Box->SetMobility(EComponentMobility::Static);
        Box->SetRelativeLocation(V3(V));
        Box->SetRelativeRotation(FRotator(V[7]->AsNumber(),V[6]->AsNumber(),V[8]->AsNumber()));
        Box->SetBoxExtent(V3(V,3,50.),false);
        Box->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
        Box->SetGenerateOverlapEvents(false);
        Box->SetHiddenInGame(true);
        Box->SetCanEverAffectNavigation(false);
        Box->RegisterComponent();
        ++I;
    }
    return true;
}
bool FSite::AddLandscape()
{
    TArray<uint8> Bytes;
    constexpr int32 N=1009;
    if (!FFileHelper::LoadFileToArray(Bytes,*(Root/TEXT("GeoData/HYC/HYC_play.r16"))) || Bytes.Num()!=2*N*N)
    {
        UE_LOG(LogSCImport,Error,TEXT("Height data must be 1009x1009 unsigned 16-bit."));
        return false;
    }
    UE_LOG(LogSCImport,Display,TEXT("SC Importing 8x8 landscape components"));
    TArray<uint16> Samples;
    Samples.SetNumUninitialized(N*N);
    FMemory::Memcpy(Samples.GetData(),Bytes.GetData(),Bytes.Num());
    TMap<FGuid,TArray<uint16>> Heights;
    Heights.Add(FGuid(),MoveTemp(Samples));
    TMap<FGuid,TArray<FLandscapeImportLayerInfo>> Paint;
    Paint.Add(FGuid(),TArray<FLandscapeImportLayerInfo>());
    ALandscape* Terrain=World->SpawnActor<ALandscape>(FVector(-53000,-93000,0),FRotator::ZeroRotator);
    if (!Terrain) return false;
    Label(Terrain,TEXT("HYC_1009_Copernicus"),TEXT("Terrain"));
    Terrain->SetActorScale3D(FVector(125,125,100));
    if (UMaterialInterface* Mat=Materials.FindRef(TEXT("Terrain"))) Terrain->LandscapeMaterial=Mat;
    Terrain->Import(FGuid::NewGuid(),0,0,N-1,N-1,2,63,Heights,nullptr,Paint,ELandscapeImportAlphamapType::Additive,TArrayView<const FLandscapeLayer>());
    if (Terrain->LandscapeComponents.Num()!=64) return false;
    Terrain->SetActorLocation(FVector(-53000,-93000,0));
    Terrain->PostEditChange();
    UE_LOG(LogSCImport,Display,TEXT("SC Terrain %d components at %s, scale %s"),Terrain->LandscapeComponents.Num(),*Terrain->GetActorLocation().ToString(),*Terrain->GetActorScale3D().ToString());
    return true;
}
static bool PopulateSky(UWorld* W)
{
    ASkyAtmosphere* Air=W->SpawnActor<ASkyAtmosphere>(FVector(0,0,-3500),FRotator::ZeroRotator);
    if (!Air) return false;
    Label(Air,TEXT("Chongqing basin"),TEXT("Light"));
    AVolumetricCloud* Cloud=W->SpawnActor<AVolumetricCloud>();
    if (!Cloud) return false;
    UVolumetricCloudComponent* Layer=Cloud->FindComponentByClass<UVolumetricCloudComponent>();
    UMaterialInterface* Vapor=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst"));
    if (!Layer || !Vapor) return false;
    Layer->SetMaterial(Vapor);
    Layer->SetLayerBottomAltitude(1.43f);
    Layer->SetLayerHeight(3.68f);
    Layer->SetViewSampleCountScale(.76f);
    Layer->SetReflectionViewSampleCountScale(.34f);
    Layer->SetShadowViewSampleCountScale(.5f);
    Label(Cloud,TEXT("Jialing cloud ceiling"),TEXT("Light"));
    UDirectionalLightComponent* Sun;
    ADirectionalLight* Key=W->SpawnActor<ADirectionalLight>(FVector(2600,-5400,11700),FRotator(-14,118,0));
    if (!Key) return false;
    Sun=CastChecked<UDirectionalLightComponent>(Key->GetLightComponent());
    Sun->SetMobility(EComponentMobility::Movable);
    Sun->SetAtmosphereSunLight(true);
    Sun->SetLightColor(FLinearColor(0.44f,0.58f,1.f));
    Sun->SetIntensity(1.35f);
    Sun->SetLightSourceAngle(1.1f);
    Sun->SetCastShadows(true);
    Sun->SetVolumetricScatteringIntensity(.8f);
    Sun->ContactShadowLengthInWS=1;
    Sun->ContactShadowLength=12.f;
    Label(Key,TEXT("Dusk sun"),TEXT("Light"));
    ASkyLight* Sky=W->SpawnActor<ASkyLight>(FVector(0,0,8500),FRotator::ZeroRotator);
    if (!Sky) return false;
    Sky->GetLightComponent()->SetMobility(EComponentMobility::Movable);
    Sky->GetLightComponent()->SetIntensity(1.f);
    Sky->GetLightComponent()->SetRealTimeCaptureEnabled(true);
    Label(Sky,TEXT("Reflected sky"),TEXT("Light"));
    AExponentialHeightFog* Mist=W->SpawnActor<AExponentialHeightFog>(FVector(0,0,-1700),FRotator::ZeroRotator);
    if (!Mist) return false;
    auto* Fog=Mist->GetComponent();
    Fog->SetMobility(EComponentMobility::Movable);
    Fog->SetFogDensity(.033f);
    Fog->SetFogHeightFalloff(.18f);
    Fog->SetStartDistance(600.f);
    Fog->SetVolumetricFog(true);
    Fog->SetVolumetricFogDistance(13000.f);
    Label(Mist,TEXT("River haze"),TEXT("Light"));
    APostProcessVolume* Grade=W->SpawnActor<APostProcessVolume>();
    if (!Grade) return false;
    Grade->bUnbound=true;
    FPostProcessSettings& PP=Grade->Settings;
    // Warm shop lighting reaches woodwork from the pavement. Skylight should not cut through the arcade.
    PP.bOverride_DynamicGlobalIlluminationMethod=true;
    PP.DynamicGlobalIlluminationMethod=EDynamicGlobalIlluminationMethod::Lumen;
    PP.bOverride_ReflectionMethod=true;
    PP.ReflectionMethod=EReflectionMethod::Lumen;
    PP.bOverride_LumenSceneLightingQuality=true; PP.LumenSceneLightingQuality=1.5f;
    PP.bOverride_LumenSceneDetail=true; PP.LumenSceneDetail=1.42f;
    PP.bOverride_LumenFinalGatherQuality=true; PP.LumenFinalGatherQuality=1.6f;
    PP.bOverride_LumenSceneViewDistance=true; PP.LumenSceneViewDistance=32000.f;
    PP.bOverride_LumenMaxTraceDistance=true; PP.LumenMaxTraceDistance=42000.f;
    PP.bOverride_LumenSkylightLeaking=true; PP.LumenSkylightLeaking=0.f;
    PP.bOverride_LumenSceneLightingUpdateSpeed=true; PP.LumenSceneLightingUpdateSpeed=1.35f;
    PP.bOverride_LumenFinalGatherLightingUpdateSpeed=true; PP.LumenFinalGatherLightingUpdateSpeed=1.35f;
    PP.bOverride_LumenReflectionQuality=true; PP.LumenReflectionQuality=1.4f;
    PP.bOverride_LumenMaxRoughnessToTraceReflections=true; PP.LumenMaxRoughnessToTraceReflections=.45f;
    PP.bOverride_AutoExposureMethod=true;
    PP.AutoExposureMethod=AEM_Manual;
    PP.bOverride_AutoExposureApplyPhysicalCameraExposure=true;
    PP.AutoExposureApplyPhysicalCameraExposure=false;
    PP.bOverride_AutoExposureBias=true; PP.AutoExposureBias=-.33f;
    PP.bOverride_BloomIntensity=true; PP.BloomIntensity=.32f;
    PP.bOverride_VignetteIntensity=true; PP.VignetteIntensity=.24f;
    PP.bOverride_ColorSaturation=true; PP.ColorSaturation=FVector4(1,1,1,.935);
    PP.bOverride_MotionBlurAmount=true; PP.MotionBlurAmount=.28f;
    PP.bOverride_FilmGrainIntensity=true; PP.FilmGrainIntensity=.065f;
    PP.bOverride_SceneFringeIntensity=true; PP.SceneFringeIntensity=.18f;
    Label(Grade,TEXT("Hongyadong grade"),TEXT("Light"));
    return true;
}
bool FSite::CreateLevel()
{
    World=UEditorLoadingAndSavingUtils::NewBlankMap(false);
    if (!World) return false;
    World->GetWorldSettings()->KillZ=-6200.f;
    World->GetWorldSettings()->bForceNoPrecomputedLighting=true;
    if (!FParse::Param(*Flags,TEXT("NoLandscape")) && !AddLandscape()) return false;
    if (!PopulateSky(World)) return false;
    for (const auto& Entry:Source->GetArrayField(TEXT("meshes")))
    {
        if (!AddGeometry(Entry->AsObject())) return false;
    }
    if (!AddCollisions()) return false;
    auto* Player=World->SpawnActor<APlayerStart>(FVector(11180,-244,142),FRotator(0,25,0));
    if (!Player) return false;
    Label(Player,TEXT("Riverside start"),TEXT("Play"));
    for (const auto& Entry:Source->GetArrayField(TEXT("cameras")))
    {
        const auto& Cam=Entry->AsObject();
        if (!Cam->HasField(TEXT("loc")) || !Cam->HasField(TEXT("aim"))) continue;
        FVector P=V3(Cam->GetArrayField(TEXT("loc")));
        FRotator R=(V3(Cam->GetArrayField(TEXT("aim")))-P).Rotation();
        R.Roll=Num(Cam,TEXT("roll"));
        ACameraActor* Camera=World->SpawnActor<ACameraActor>(P,R);
        if (!Camera) return false;
        Camera->GetCameraComponent()->SetFieldOfView(Num(Cam,TEXT("hfov"),60.f));
        Label(Camera,TEXT("Reference_")+Str(Cam,TEXT("id")),TEXT("Reference"));
    }
    UE_LOG(LogSCImport,Display,TEXT("SC Saving playable map"));
    FlushBuild();
    return UEditorLoadingAndSavingUtils::SaveMap(World,TEXT("/Game/Maps/Hongyadong"));
}
}

