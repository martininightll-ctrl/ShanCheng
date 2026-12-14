#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "WheeledVehiclePawn.h"
#include "ChaosVehicleWheel.h"
#include "SCActors.generated.h"

class FSCRiver;
class UChaosWheeledVehicleMovementComponent;
class UCameraComponent;
class UMaterialInstanceDynamic;
class USpotLightComponent;
class UPointLightComponent;
class UAnimSequence;
class USkeletalMesh;
class UStaticMeshComponent;
class ASCRider;

UCLASS()
class USCLocomotion : public UAnimInstance
{
    GENERATED_BODY()
public:
    virtual void NativeInitializeAnimation() override;
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
    UPROPERTY(Transient)
    TArray<TObjectPtr<UAnimSequence>> Takes;
};

struct FSCFlight
{
    FVector Start,Along,Across;
    float Run=0.f,Width=0.f,Height=0.f,Length=0.f;
    int32 Treads=0;
};

UCLASS()
class ASCRider : public ACharacter
{
    GENERATED_BODY()
public:
    ASCRider();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void Landed(const FHitResult& Hit) override;
    void Dress(int32 Model,USkeletalMesh* Body,float Scale,bool Citizen);
    void PlaceFeet(const FVector& Feet,float Yaw,bool Reset=true);
    void WalkInput(const FVector& Direction,bool Sprint,float Strength=1.f);
    void Ride(bool InSeat,bool Hide);
    FVector Feet() const;
    FVector Cornea() const;
    FVector SolePoint(bool Right) const;
    float MovementSpeed=0.f;
    float StrideScale=1.f;
    float StrideOffset=0.f;
    float WalkDistance=0.f;
    float LandingAge=10.f;
    float AirTime=0.f;
    float FootLeft=0.f,FootRight=0.f;
    TArray<FSCFlight> Flights;
    int32 Flight=INDEX_NONE,LandingStep=INDEX_NONE;
    float StairWeight=0.f,StairPitch=0.f,StairSpeed=1000.f,PlantPhase=0.f,MarkTime=0.f;
    float LastStairSound=-1.f;
    bool Upward=true;
    FVector AnkleWorld[2]={FVector::ZeroVector,FVector::ZeroVector};
    FVector ToeDir[2]={FVector::ZeroVector,FVector::ZeroVector};
    float Planted[2]={0.f,0.f};
    void FollowSteps(float Dt);
    float LookYaw=0.f;
    float TalkAge=-1.f;
    float Mouth=0.f,LipRound=0.f,LipSpread=0.f,Accent=0.f;
    float FocusYaw=0.f,FocusPitch=0.f,EyeU=0.f,EyeV=0.f;
    bool bAttending=false;
    float BodyLean=0.f;
    float CarSteering=0.f;
    bool bSportRim=false;
    float SitAmount=0.f;
    float Umbrella=0.f;
    float ShoulderLoad=0.f;
    float ParcelBlend=0.f,ParcelReach=0.f,ParcelGive=0.f,ParcelYaw=0.f;
    FVector ParcelGrip=FVector::ZeroVector;
    TWeakObjectPtr<class UInstancedStaticMeshComponent> ParcelMesh;
    // Left and right grips share a world-space constraint on the transfer frame.
    TWeakObjectPtr<class UInstancedStaticMeshComponent> OtherParcel;
    float LeftCarry=0.f,LeftMeet=0.f;
    FVector LeftGrip=FVector::ZeroVector;
    void HangParcel();
    float CounterAge=0.f;
    FVector RightTarget=FVector::ZeroVector,LeftTarget=FVector::ZeroVector;
    FQuat WorkTool=FQuat::Identity;
    float Wave=0.f;
    float Reach=0.f;
    float SlideSeat=-1.f;
    float GraspWeight=0.f;
    FVector DoorHandle=FVector::ZeroVector;
    FVector PlantedToe=FVector::ZeroVector;
    bool bCivilian=false;
    bool bSeated=false;
    bool bTransition=false;
    bool bFallingNow=false;
    float Jets=0.f;
    int32 Style=1;
    int32 StreetRole=0;
    float StepGrade=0.f;
    float HandleTime=-1.f;
    float TurnRate=0.f;
    float ClothSlip=0.f,ClothSpring=0.f,ClothSpeed=0.f,ClothBend=0.f;
    float PreviousYaw=0.f, PreviousFloorZ=0.f;
};

UCLASS()
class USCFrontTire : public UChaosVehicleWheel
{
    GENERATED_BODY()
public:
    USCFrontTire();
};

UCLASS()
class USCRearTire : public UChaosVehicleWheel
{
    GENERATED_BODY()
public:
    USCRearTire();
};

UCLASS()
class USCFrontTrail : public USCFrontTire
{
    GENERATED_BODY()
public:
    USCFrontTrail();
};

UCLASS()
class USCRearTrail : public USCRearTire
{
    GENERATED_BODY()
public:
    USCRearTrail();
};

UCLASS()
class ASCDrive : public AWheeledVehiclePawn
{
    GENERATED_BODY()
public:
    ASCDrive();
    void Configure(bool Trail);
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void NotifyHit(UPrimitiveComponent* MyComp,AActor* Other,UPrimitiveComponent* OtherComp,bool bSelfMoved,
        FVector HitLocation,FVector HitNormal,FVector NormalImpulse,const FHitResult& Hit) override;
    UChaosWheeledVehicleMovementComponent* Motor() const;
    void Input(float Gas,float Steer,bool Brake);
    void Park(bool On);
    void Light(bool On);
    void ResetTo(const FTransform& Where);
    float SpeedKmh() const;
    FVector Door(float Side=1.f) const;
    FVector Seat() const;
    virtual void OpenDoor(float Amount) {}
    virtual FVector Pull(bool Inside) const {return Door(-.77f)+FVector(0,0,71);}
    virtual void Indicators() {}
    bool bUtility=false;
    bool bParked=true;
    bool bBeams=false;
    bool bBraking=false;
    float Steering=0.f;
    float SteeringRack=0.f;
    UPROPERTY(Transient)
    TArray<TObjectPtr<UStaticMeshComponent>> Needles;
    UPROPERTY(Transient)
    TObjectPtr<UStaticMeshComponent> TrailRim;
    float Dials[2]={0.f,0.f};
    float TouchTime=-10.f;
    float ImpactSpeed=0.f;
    FVector Impact=FVector::ZeroVector;
    FVector ImpactNormal=FVector::UpVector;
    float SpeedBefore=0.f;
    UPROPERTY(Transient)
    TArray<TObjectPtr<USpotLightComponent>> Beams;
    UPROPERTY(Transient)
    TArray<TObjectPtr<UPointLightComponent>> Brakes;
};

UCLASS()
class ASCTouring : public ASCDrive
{
    GENERATED_BODY()
public:
    ASCTouring();
    virtual void BeginPlay() override;
    virtual void OpenDoor(float Amount) override;
    virtual FVector Pull(bool Inside) const override;
    virtual void Indicators() override;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Chassis;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> DriverSide;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> PassengerSide;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> SteeringWheel;
    UPROPERTY()
    TObjectPtr<USpotLightComponent> Instruments;
    float EntryLight=0.f;
    bool bDrivingPOV=false;
    float CoverAge=0.f;
    float DialLevel=-1.f;
    UPROPERTY(Transient)
    TObjectPtr<UMaterialInstanceDynamic> TailRibbon;
    UPROPERTY(Transient)
    TObjectPtr<UMaterialInstanceDynamic> StopLight;
    UPROPERTY(Transient)
    TObjectPtr<UMaterialInstanceDynamic> HeadRibbon;
    UPROPERTY(Transient)
    TObjectPtr<UMaterialInstanceDynamic> Washers;
    UPROPERTY(Transient)
    TObjectPtr<UMaterialInstanceDynamic> ScreenGlass;
    bool bClearingGlass=false;
    virtual void Tick(float DeltaSeconds) override;
    UPROPERTY()
    TArray<TObjectPtr<UStaticMeshComponent>> RollingStock;
    FVector HubRest[4] = {};
    FVector HubMid = FVector::ZeroVector;
};

UCLASS()
class ASCTrail : public ASCDrive
{
    GENERATED_BODY()
public:
    ASCTrail();
};

UCLASS()
class ASCPlayer : public APlayerController
{
    GENERATED_BODY()
public:
    ASCPlayer();
    virtual void BeginPlay() override;
    virtual void PlayerTick(float DeltaSeconds) override;
    virtual void UpdateCameraManager(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    TSharedPtr<FSCRiver> River;
};

UCLASS()
class ASCRiverHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
};

UCLASS()
class ASCGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ASCGameMode();
};

