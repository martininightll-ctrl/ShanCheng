#include "SCActors.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "Curves/CurveFloat.h"
#include "UObject/ConstructorHelpers.h"

USCFrontTire::USCFrontTire()
{
    AxleType=EAxleType::Front;
    WheelRadius=39.f; WheelWidth=35.f;
    FrictionForceMultiplier=2.97f;
    MaxSteerAngle=38.5f;
    bAffectedBySteering=true;
    bAffectedByHandbrake=false;
    bAffectedByBrake=true;
    bAffectedByEngine=true;
    MaxBrakeTorque=4220.f;
    MaxHandBrakeTorque=0.f;
    SuspensionDampingRatio=.61f;
}
USCRearTire::USCRearTire()
{
    AxleType=EAxleType::Rear;
    WheelRadius=40.f; WheelWidth=40.f;
    FrictionForceMultiplier=3.28f;
    MaxSteerAngle=0.f;
    bAffectedBySteering=false;
    bAffectedByHandbrake=true;
    bAffectedByEngine=true;
    bAffectedByBrake=true;
    MaxBrakeTorque=3590.f;
    MaxHandBrakeTorque=6350.f;
    SlipThreshold=105.f;
    SkidThreshold=104.f;
    SuspensionDampingRatio=.61f;
}
USCFrontTrail::USCFrontTrail()
{
    WheelRadius=50.f;WheelWidth=41.f;
    FrictionForceMultiplier=3.56f;
    CorneringStiffness=750.f;
    SuspensionMaxRaise=20.f;SuspensionMaxDrop=20.f;
    WheelLoadRatio=1.f;SpringRate=100.f;SpringPreload=100.f;
    MaxBrakeTorque=3650.f;
    SweepShape=ESweepShape::Shapecast;
}
USCRearTrail::USCRearTrail()
{
    WheelRadius=50.f;WheelWidth=41.f;
    FrictionForceMultiplier=3.86f;
    CorneringStiffness=750.f;
    SuspensionMaxRaise=20.f;SuspensionMaxDrop=20.f;
    WheelLoadRatio=1.f;SpringRate=100.f;SpringPreload=100.f;
    MaxBrakeTorque=3420.f;
    SweepShape=ESweepShape::Shapecast;
}
UChaosWheeledVehicleMovementComponent* ASCDrive::Motor() const
{
    return CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovement());
}
ASCDrive::ASCDrive() : Super(FObjectInitializer::Get())
{
    PrimaryActorTick.bCanEverTick=true;
    GetMesh()->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    GetMesh()->SetNotifyRigidBodyCollision(true);
    GetMesh()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Overlap);
    GetMesh()->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
    GetMesh()->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    GetMesh()->SetCanEverAffectNavigation(false);
}
ASCTouring::ASCTouring()
{
    static ConstructorHelpers::FObjectFinder<USkeletalMesh> Body(TEXT("/Game/Vehicles/SportsCar/SKM_SportsCar.SKM_SportsCar"));
    static ConstructorHelpers::FClassFinder<UAnimInstance> Anim(TEXT("/Game/Vehicles/SportsCar/ABP_SportsCar"));
    GetMesh()->SetSkeletalMeshAsset(Body.Object);
    GetMesh()->SetAnimInstanceClass(Anim.Class);
    // The Chaos sports rig carries wheel pivots, suspension and collision.
    // The exterior panels, glazing and four wheels are separate template meshes.
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Frame(TEXT("/Game/Vehicles/SportsCar/SM_SportsCar.SM_SportsCar"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Lights(TEXT("/Game/Vehicles/SportsCar/SM_SportsCar_Glass.SM_SportsCar_Glass"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Rim(TEXT("/Game/Vehicles/SportsCar/SM_SportsCar_Wheel.SM_SportsCar_Wheel"));
    const TCHAR* Labels[]={TEXT("Hull"),TEXT("FL"),TEXT("FR"),TEXT("BL"),TEXT("BR"),TEXT("Optics")};
    const TCHAR* Sockets[]={TEXT("None"),TEXT("Phys_Wheel_FL"),TEXT("Phys_Wheel_FR"),TEXT("Phys_Wheel_BL"),TEXT("Phys_Wheel_BR"),TEXT("None")};
    for (int32 I=0;I<6;++I)
    {
        auto* Part=CreateDefaultSubobject<UStaticMeshComponent>(FName(Labels[I]));
        Part->SetupAttachment(GetMesh());
        Part->SetStaticMesh(I==0 ? Frame.Object : I==5 ? Lights.Object : Rim.Object);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCastShadow(I!=5);
        if (I==0) Chassis=Part;
        if (I>=1 && I<=4 && Body.Object && Rim.Object)
        {
            // Keep the hub anchor in chassis space. Update only the three
            // degrees of freedom delivered by Chaos, independently of ABP LOD.
            const auto& Ref=Body.Object->GetRefSkeleton();
            int32 Joint=Ref.FindBoneIndex(FName(Sockets[I]));
            FTransform Bone=FTransform::Identity;
            while (Joint!=INDEX_NONE) { Bone=Bone*Ref.GetRefBonePose()[Joint];Joint=Ref.GetParentIndex(Joint); }
            const float Side=(I==2 || I==4)?1.f:-1.f;
            HubMid=Rim.Object->GetBoundingBox().GetCenter();
            const FQuat Face=FRotator(0,HubMid.Y*Side>0.?0.:180.,0).Quaternion();
            HubRest[I-1]=Bone.GetLocation()+FVector(0,2.*Side,0);
            Part->SetRelativeLocationAndRotation(HubRest[I-1]-Face.RotateVector(HubMid),Face);
            RollingStock.Add(Part);
        }
    }
    DriverSide=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FrontLeftDoor"));
    PassengerSide=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FrontRightDoor"));
    SteeringWheel=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SteeringWheel"));
    for (auto* D:{DriverSide.Get(),PassengerSide.Get(),SteeringWheel.Get()})
    {
        D->SetupAttachment(GetMesh());
        D->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        D->SetCanEverAffectNavigation(false);
    }
    Instruments=CreateDefaultSubobject<USpotLightComponent>(TEXT("Instruments"));
    Instruments->SetupAttachment(GetMesh());
    Instruments->SetRelativeLocationAndRotation(FVector(29.,-12.,73.),FRotator(18.,-147.,0.));
    Instruments->SetLightColor(FLinearColor(.63f,.816f,1.f));
    Instruments->SetIntensityUnits(ELightUnits::Lumens);
    Instruments->SetAttenuationRadius(91.2f);
    Instruments->SetSourceRadius(10.6f);
    Instruments->SetInnerConeAngle(37.f);
    Instruments->SetOuterConeAngle(63.f);
    Instruments->SetCastShadows(false);
    Instruments->SetVolumetricScatteringIntensity(.019f);
    Instruments->SetIntensity(0.f);
    Instruments->SetVisibility(false);
    Configure(false);
}
void ASCTouring::BeginPlay()
{
    if (auto* Frame=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/ShanCheng/Geometry/Motor/SM_SCoupeHull.SM_SCoupeHull")))
    {
        auto* Right=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/ShanCheng/Geometry/Motor/SM_SCoupeRight.SM_SCoupeRight"));
        auto* Left=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/ShanCheng/Geometry/Motor/SM_SCoupeLeft.SM_SCoupeLeft"));
        auto* Top=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/ShanCheng/Materials/MI_SportPaint.MI_SportPaint"));
        if (!Top) Top=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Vehicles/SportsCar/Materials/MI_SportsCarBody.MI_SportsCarBody"));
        auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Vehicles/SportsCar/Materials/M_SportsCarChasis.M_SportsCarChasis"));
        if (Left && Right && Top && Base)
        {
            if (auto* RimMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/ShanCheng/Geometry/Motor/SM_SCoupeSteering.SM_SCoupeSteering")))
                SteeringWheel->SetStaticMesh(RimMesh);
            Chassis->SetStaticMesh(Frame);
            DriverSide->SetStaticMesh(Left);
            PassengerSide->SetStaticMesh(Right);
            for (auto* Exterior:{Chassis.Get(),DriverSide.Get(),PassengerSide.Get()})
                Exterior->SetMaterialByName(TEXT("SportPaint"),Top);
            Chassis->SetMaterialByName(TEXT("SportUnder"),Base);
            TailRibbon=Chassis->CreateDynamicMaterialInstance(Chassis->GetMaterialIndex(TEXT("MotorTails")));
            StopLight=Chassis->CreateDynamicMaterialInstance(Chassis->GetMaterialIndex(TEXT("MotorStop")));
            HeadRibbon=Chassis->CreateDynamicMaterialInstance(Chassis->GetMaterialIndex(TEXT("MotorFront")));
            Washers=Chassis->CreateDynamicMaterialInstance(Chassis->GetMaterialIndex(TEXT("MotorWipes")));
            ScreenGlass=Chassis->CreateDynamicMaterialInstance(Chassis->GetMaterialIndex(TEXT("MotorScreen")));
            OpenDoor(0.f);Indicators();
        }
    }
    Super::BeginPlay();
}
void ASCTouring::OpenDoor(float Amount)
{
    EntryLight=FMath::Clamp(Amount*1.65f,0.f,1.f);
    const FVector Hinge(68.8,-99.1,41.2);
    // A short offset link clears the jamb, then the panel rotates about the front pin.
    const FQuat Q=FRotator(0.,58.7*Amount,-3.35*Amount).Quaternion();
    const FVector Shift(1.1*Amount,-4.31*Amount,1.37*Amount);
    DriverSide->SetRelativeLocationAndRotation(Hinge-Q.RotateVector(Hinge)+Shift,Q);
}
FVector ASCTouring::Pull(bool Inside) const
{
    return DriverSide->GetComponentTransform().TransformPosition(Inside?FVector(2,-70,48):FVector(-42,-101,67.1));
}
void ASCTouring::Indicators()
{
    if (TailRibbon) TailRibbon->SetScalarParameterValue(TEXT("Glow"),bBraking?54.f:bBeams?18.5f:.09f);
    if (StopLight) StopLight->SetScalarParameterValue(TEXT("Glow"),bBraking?61.f:.02f);
    if (HeadRibbon) HeadRibbon->SetScalarParameterValue(TEXT("Glow"),bBeams?47.f:.03f);
}
void ASCTouring::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const bool bMotorRunning=!bParked || bBeams;
    const FVector Location=GetActorLocation();
    const bool Tunnel=Location.X<-23100. && Location.Y>-2900. && Location.Z<2650.;
    CoverAge=Tunnel ? CoverAge+DeltaSeconds : 0.f;
    // Finish the last wipe and wait for the sweep to reach its parked arc.
    const float Cursor=FMath::Frac(GetWorld()->GetTimeSeconds()*.663f);
    const bool bAtRest=Cursor>.867f || Cursor<.014f;
    const bool bRequest=bMotorRunning && CoverAge<1.73f;
    const bool bActiveMotor=bRequest==bClearingGlass || bAtRest?bRequest:bClearingGlass;
    if (bActiveMotor!=bClearingGlass)
    {
        bClearingGlass=bActiveMotor;
        if (Washers) Washers->SetScalarParameterValue(TEXT("Wipe"),bActiveMotor ? 1.f:0.f);
        if (ScreenGlass) ScreenGlass->SetScalarParameterValue(TEXT("Wipe"),bMotorRunning ? 1.f:0.f);
    }
    float LightLevel=FMath::Max(EntryLight,bDrivingPOV?.639f:bBeams?.216f:0.f);
    if (FMath::Abs(DialLevel-LightLevel)>.001f)
    {
        DialLevel=LightLevel;
        if (DialLevel>0.f)
        {
            Instruments->SetLightColor(FMath::Lerp(FLinearColor(.386f,.659f,1.f),FLinearColor(1.f,.634f,.328f),EntryLight));
            Instruments->SetIntensity(5.371f*LightLevel);
        }
        Instruments->SetVisibility(DialLevel>0.f);
    }
    SteeringRack=FMath::FInterpTo(SteeringRack,Steering,DeltaSeconds,10.7f);
    if (SteeringWheel && SteeringWheel->GetStaticMesh())
    {
        const FVector Centre(30.1,-36.,57.3);
        const FQuat Q(FVector(-.96596,0.,.25825).GetSafeNormal(),.882*SteeringRack);
        SteeringWheel->SetRelativeLocationAndRotation(Centre-Q.RotateVector(Centre),Q);
    }
    auto* V=Motor();
    if (!V || RollingStock.Num()!=4 || V->Wheels.Num()!=4 ||
        !V->PhysicsVehicleOutput() || V->PhysicsVehicleOutput()->Wheels.Num()!=4) return;
    for (int I=0;I<4;++I)
    {
        auto* Wheel=V->Wheels[I].Get();
        auto* Rim=RollingStock[I].Get();
        if (!Wheel || !Rim) continue;
        const float Offset=FMath::Clamp(Wheel->GetSuspensionOffset(),-Wheel->SuspensionMaxDrop,Wheel->SuspensionMaxRaise);
        const FVector Hub=HubRest[I]-Wheel->GetSuspensionAxis()*Offset;
        const FQuat Roll=FRotator(Wheel->GetRotationAngle(),Wheel->GetSteerAngle(),0).Quaternion();
        const FQuat Pose=Roll*FRotator(0,(I&1)?0.:180.,0).Quaternion();
        Rim->SetRelativeLocationAndRotation(Hub-Pose.RotateVector(HubMid),Pose);
    }
}
ASCTrail::ASCTrail()
{
    static ConstructorHelpers::FObjectFinder<USkeletalMesh> Body(TEXT("/Game/Vehicles/OffroadCar/SKM_Offroad.SKM_Offroad"));
    static ConstructorHelpers::FClassFinder<UAnimInstance> Anim(TEXT("/Game/Vehicles/OffroadCar/Offroad_AnimBP"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Frame(TEXT("/Game/Vehicles/OffroadCar/SM_Offroad_Body.SM_Offroad_Body"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Tire(TEXT("/Game/Vehicles/OffroadCar/SM_Offroad_Tire.SM_Offroad_Tire"));
    GetMesh()->SetSkeletalMeshAsset(Body.Object);
    GetMesh()->SetAnimInstanceClass(Anim.Class);
    const TCHAR* PartNames[]={TEXT("Hull"),TEXT("FL"),TEXT("FR"),TEXT("BL"),TEXT("BR")};
    const TCHAR* Sockets[]={TEXT("None"),TEXT("VisWheel_FL"),TEXT("VisWheel_FR"),TEXT("VisWheel_BL"),TEXT("VisWheel_BR")};
    for (int32 I=0;I<5;++I)
    {
        auto* Part=CreateDefaultSubobject<UStaticMeshComponent>(FName(PartNames[I]));
        Part->SetupAttachment(GetMesh(),FName(Sockets[I]));
        Part->SetStaticMesh(I ? Tire.Object : Frame.Object);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        if (I==2 || I==4) Part->SetRelativeRotation(FRotator(0,180,0));
    }
    Configure(true);
}
void ASCDrive::Configure(bool Trail)
{
    bUtility=Trail;
    auto* V=Motor();
    V->ChassisHeight=Trail ? 160.f : 144.f;
    V->DragCoefficient=Trail ? .41f : .31f;
    V->DownforceCoefficient=Trail ? .15f : .31f;
    V->bLegacyWheelFrictionPosition=!Trail;
    V->bEnableCenterOfMassOverride=true;
    V->CenterOfMassOverride=FVector(0,0,Trail ? 62.f : 38.f);
    V->SetRequiresControllerForInputs(false);
    V->WheelSetups.SetNum(4);
    const FName Hubs[]={TEXT("Phys_Wheel_FL"),TEXT("Phys_Wheel_FR"),TEXT("Phys_Wheel_BL"),TEXT("Phys_Wheel_BR")};
    const FName TrailHubs[]={TEXT("PhysWheel_FL"),TEXT("PhysWheel_FR"),TEXT("PhysWheel_BL"),TEXT("PhysWheel_BR")};
    for (int32 I=0;I<4;++I)
    {
        auto& Wheel=V->WheelSetups[I];
        Wheel.WheelClass=Trail ? (I<2 ? USCFrontTrail::StaticClass() : USCRearTrail::StaticClass()) :
            (I<2 ? USCFrontTire::StaticClass() : USCRearTire::StaticClass());
        Wheel.BoneName=Trail ? TrailHubs[I] : Hubs[I];
        Wheel.AdditionalOffset=FVector::ZeroVector;
    }
    auto& E=V->EngineSetup;
    E.MaxTorque=Trail ? 510.f : 605.f;
    E.MaxRPM=Trail ? 5550.f : 6900.f;
    E.EngineIdleRPM=900.f;
    E.EngineBrakeEffect=.135f;
    E.EngineRevUpMOI=5.5f;
    E.EngineRevDownRate=557.f;
    auto* Power=E.TorqueCurve.GetRichCurve();
    Power->Reset();
    Power->AddKey(0.f,.58f);
    Power->AddKey(1250.f,.77f);
    Power->AddKey(E.MaxRPM*.49f,1.f);
    Power->AddKey(E.MaxRPM*.79f,.941f);
    Power->AddKey(E.MaxRPM,.758f);
    V->DifferentialSetup.DifferentialType=EVehicleDifferential::AllWheelDrive;
    V->DifferentialSetup.FrontRearSplit=Trail ? .5f : .34f;
    auto& T=V->TransmissionSetup;
    T.bUseAutomaticGears=true;
    T.bUseAutoReverse=true;
    T.FinalRatio=Trail ? 3.76f : 3.13f;
    T.ChangeUpRPM=E.MaxRPM*.887f;
    T.ChangeDownRPM=1800.f;
    T.GearChangeTime=.16f;
    T.TransmissionEfficiency=.912f;
    T.ForwardGearRatios={4.12f,2.47f,1.79f,1.24f,1.0f,.81f};
    T.ReverseGearRatios={3.85f};
    auto& S=V->SteeringSetup;
    S.SteeringType=ESteeringType::Ackermann;
    S.AngleRatio=.76f;
    auto* SteeringCurve=S.SteeringCurve.GetRichCurve();
    SteeringCurve->Reset();
    SteeringCurve->AddKey(0.f,1.f);
    SteeringCurve->AddKey(12.f,.87f);
    SteeringCurve->AddKey(25.f,.57f);
    SteeringCurve->AddKey(45.f,.305f);
    SteeringCurve->AddKey(74.f,.183f);
    SteeringCurve->AddKey(115.f,.117f);
}
void ASCDrive::BeginPlay()
{
    Super::BeginPlay();
    if (!GetMesh()->IsSimulatingPhysics()) GetMesh()->SetSimulatePhysics(true);
    auto AddDetail=[this](const TCHAR* Label)
    {
        const FString Asset=FString::Printf(TEXT("/Game/ShanCheng/Geometry/Motor/SM_SCoupe%s.SM_SCoupe%s"),Label,Label);
        auto* Detail=NewObject<UStaticMeshComponent>(this);
        Detail->SetupAttachment(GetMesh());
        Detail->SetMobility(EComponentMobility::Movable);
        Detail->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Asset));
        Detail->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Detail->SetCanEverAffectNavigation(false);
        Detail->RegisterComponent();
        return Detail;
    };
    if (bUtility)
    {
        AddDetail(TEXT("TrailDash"));
        TrailRim=AddDetail(TEXT("Steering"));
        TrailRim->SetRelativeLocation(FVector(15.,-3.,50.8));
    }
    for (int32 J=0;J<2;++J) Needles.Add(AddDetail(TEXT("Hand")));
    for (float Sign : {-1.f,1.f})
    {
        auto* L=NewObject<USpotLightComponent>(this);
        L->SetupAttachment(GetMesh());
        L->SetMobility(EComponentMobility::Movable);
        L->SetRelativeLocationAndRotation(FVector(bUtility?189:206,Sign*71,bUtility?99:64),FRotator(-5.4,Sign*2.85,0));
        L->SetLightColor(FLinearColor(.893f,.942f,1.f));
        L->SetVolumetricScatteringIntensity(.182f);
        L->SetIntensityUnits(ELightUnits::Lumens);
        L->SetIntensity(2450.f);
        L->SetAttenuationRadius(3690.f);
        L->SetInnerConeAngle(13.f);
        L->SetOuterConeAngle(29.5f);
        L->SetSourceRadius(7.5f);
        L->SetCastShadows(false);
        L->SetVisibility(false);
        L->RegisterComponent();
        Beams.Add(L);
        auto* Tail=NewObject<UPointLightComponent>(this);
        Tail->SetupAttachment(GetMesh());
        Tail->SetMobility(EComponentMobility::Movable);
        Tail->SetRelativeLocation(FVector(bUtility?-213:-244,Sign*72,bUtility?98:77));
        Tail->SetLightColor(FLinearColor(1.f,.022f,.008f));
        Tail->SetIntensityUnits(ELightUnits::Lumens);
        Tail->SetIntensity(148.f);
        Tail->SetAttenuationRadius(243.f);
        Tail->SetSourceRadius(10.f);
        Tail->SetCastShadows(false);
        Tail->SetVisibility(false);
        Tail->RegisterComponent();
        Brakes.Add(Tail);
    }
    Park(true);
    TInlineComponentArray<UStaticMeshComponent*> Panels;
    GetComponents(Panels);
    for (auto* D:Panels) if (D->GetStaticMesh())
        UE_LOG(LogTemp,Display,TEXT("SC Wheelhouse %s mesh=%s pos=%s scale=%s axis=%s ref=%s"),*D->GetName(),
            *D->GetStaticMesh()->GetName(),*GetActorTransform().InverseTransformPosition(D->Bounds.Origin).ToCompactString(),*D->GetComponentScale().ToCompactString(),
            *GetActorTransform().InverseTransformVectorNoScale(D->GetRightVector()).ToCompactString(),*D->GetStaticMesh()->GetBoundingBox().GetCenter().ToCompactString());
}
float ASCDrive::SpeedKmh() const {return Motor()->GetForwardSpeed()*.036f;}
void ASCDrive::Input(float Gas,float Steer,bool Brake)
{
    auto* V=Motor();
    if (bParked) return;
    Steering=FMath::Clamp(Steer,-1.f,1.f);
    const bool Stopping=(Gas<-.05f && SpeedKmh()>1.f) || Brake;
    if (Stopping!=bBraking)
    {
        bBraking=Stopping;
        Indicators();
        for (UPointLightComponent* L:Brakes) L->SetVisibility(Stopping);
    }
    V->SetSteeringInput(Steering);
    V->SetThrottleInput(FMath::Clamp(Gas,0.f,1.f));
    V->SetBrakeInput(FMath::Clamp(-Gas,0.f,1.f));
    V->SetHandbrakeInput(Brake);
}
void ASCDrive::Park(bool On)
{
    bParked=On;
    Steering=0.f;
    auto* V=Motor();
    V->SetThrottleInput(0.f);
    V->SetBrakeInput(0.f);
    V->SetSteeringInput(0.f);
    V->SetHandbrakeInput(On);
    V->SetParked(On);
    if (!On)
    {
        GetMesh()->WakeAllRigidBodies();
        V->SetSleeping(false);
        V->SetTargetGear(1,true);
    }
    else
    {
        Light(false);
        bBraking=false;
        Indicators();
        for (UPointLightComponent* L:Brakes) L->SetVisibility(false);
    }
}
void ASCDrive::Light(bool On)
{
    if (bBeams==On) return;
    bBeams=On;
    Indicators();
    for (USpotLightComponent* L:Beams) L->SetVisibility(On);
}
void ASCDrive::ResetTo(const FTransform& Where)
{
    Motor()->ResetVehicle();
    GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector);
    GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
    // The Chaos root body is authoritative. ResetPhysics on the actor
    // alone is undone by the next async physics sync on this chassis.
    SetActorLocationAndRotation(Where.GetLocation(),Where.GetRotation(),false,nullptr,ETeleportType::TeleportPhysics);
    GetMesh()->SetAllPhysicsRotation(Where.GetRotation());
    GetMesh()->SetAllPhysicsPosition(Where.GetLocation());
    GetMesh()->SetAllPhysicsLinearVelocity(FVector::ZeroVector);
    GetMesh()->SetAllPhysicsAngularVelocityInRadians(FVector::ZeroVector);
    GetMesh()->WakeAllRigidBodies();
    Park(bParked);
}
void ASCDrive::Tick(float Dt)
{
    Super::Tick(Dt);
    SpeedBefore=GetVelocity().Size2D();
    if (bUtility && TrailRim)
    {
        SteeringRack=FMath::FInterpTo(SteeringRack,Steering,Dt,10.7f);
        const FQuat Q(FVector(-.96596,0.,.25825).GetSafeNormal(),.882*SteeringRack);
        TrailRim->SetRelativeLocationAndRotation(FVector(45.1,-39.,108.1)-Q.RotateVector(FVector(30.1,-36.,57.3)),Q);
    }
    auto* V=Motor();
    if (Needles.Num()==2 && V && V->PhysicsVehicleOutput())
    {
        const float RPM=bParked?0.f:V->GetEngineRotationSpeed();
        const FVector Offset=bUtility?FVector(15.,-3.,50.8):FVector::ZeroVector;
        for (int32 J=0;J<2;++J)
        {
            const float Reading=J==0?RPM/8100.f:float(SpeedBefore)*.036f/156.f;
            Dials[J]=FMath::FInterpTo(Dials[J],FMath::Clamp(Reading,0.f,1.f),Dt,J?13.f:17.f);
            const FQuat Lean(FVector::RightVector,.193);
            const FQuat Sweep(FVector::ForwardVector,FMath::DegreesToRadians(133.-266.*Dials[J]));
            Needles[J]->SetRelativeLocationAndRotation(Offset+FVector(36.65,J?-29.1:-42.9,63.72),Lean*Sweep);
        }
    }
}
FVector ASCDrive::Door(float Side) const
{
    return GetActorTransform().TransformPosition(FVector(bUtility?-31.f:-58.f,Side*(bUtility ? 165.f : 149.f),8.f));
}
FVector ASCDrive::Seat() const
{
    return GetActorTransform().TransformPosition(bUtility ? FVector(2,-39,71) : FVector(-13,-36,20.2));
}
void ASCDrive::NotifyHit(UPrimitiveComponent* MyComp,AActor* Other,UPrimitiveComponent* OtherComp,bool SelfMoved,
    FVector Pos,FVector Normal,FVector Impulse,const FHitResult& Hit)
{
    Super::NotifyHit(MyComp,Other,OtherComp,SelfMoved,Pos,Normal,Impulse,Hit);
    if (bParked || FMath::Abs(Normal.Z)>.72f || !GetWorld() || GetWorld()->GetTimeSeconds()-TouchTime<.41f) return;
    const float Strength=FMath::Max((float)FMath::Abs(FVector::DotProduct(GetVelocity(),Normal)),SpeedBefore-(float)GetVelocity().Size2D());
    if (Strength<124.f && SpeedBefore<385.f) return;
    TouchTime=GetWorld()->GetTimeSeconds();
    ImpactSpeed=FMath::Clamp(FMath::Max(Strength,SpeedBefore*.245f),0.f,2570.f);
    Impact=Pos;
    ImpactNormal=Normal;
}

