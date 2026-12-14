#include "SCActors.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"

ASCGameMode::ASCGameMode()
{
    DefaultPawnClass=ASCRider::StaticClass();
    PlayerControllerClass=ASCPlayer::StaticClass();
    HUDClass=ASCRiverHUD::StaticClass();
    bStartPlayersAsSpectators=false;
}

ASCRider::ASCRider()
{
    PrimaryActorTick.bCanEverTick=true;
    bUseControllerRotationPitch=false;
    bUseControllerRotationYaw=false;
    bUseControllerRotationRoll=false;
    GetCapsuleComponent()->InitCapsuleSize(30.5f,89.f);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility,ECR_Ignore);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Vehicle,ECR_Overlap);
    USkeletalMeshComponent* Body=GetMesh();
    Body->SetRelativeLocationAndRotation(FVector(0,0,-90.9),FRotator(0,-90.,0));
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Body->SetGenerateOverlapEvents(false);
    Body->SetCastShadow(true);
    Body->bCastDynamicShadow=true;
    Body->SetCanEverAffectNavigation(false);
    Body->SetAnimationMode(EAnimationMode::AnimationBlueprint);
    Body->SetAnimInstanceClass(USCLocomotion::StaticClass());
    Body->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    UCharacterMovementComponent* Walk=GetCharacterMovement();
    Walk->bOrientRotationToMovement=true;
    Walk->bUseControllerDesiredRotation=false;
    Walk->RotationRate=FRotator(0.f,545.f,0.f);
    Walk->MaxWalkSpeed=198.f;
    Walk->MaxAcceleration=1180.f;
    Walk->BrakingDecelerationWalking=960.f;
    Walk->GroundFriction=7.5f;
    Walk->AirControl=.38f;
    Walk->JumpZVelocity=411.f;
    Walk->GravityScale=1.19f;
    Walk->MaxStepHeight=34.f;
    Walk->SetWalkableFloorAngle(51.f);
    Walk->bAlwaysCheckFloor=true;
    Walk->bUseFlatBaseForFloorChecks=false;
    Walk->NavAgentProps.bCanCrouch=true;
    JumpMaxCount=1;
    JumpMaxHoldTime=.089f;
}
void ASCRider::BeginPlay()
{
    Super::BeginPlay();
    if (!GetMesh()->GetSkeletalMeshAsset())
    {
        USkeletalMesh* Body=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/ShanCheng/People/SK_Rig01.SK_Rig01"));
        if (!Body)
        {
            UE_LOG(LogTemp,Error,TEXT("SC Player rig missing. Check SCAssemble commandlet results."));
            Body=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
        }
        Dress(1,Body,.97512f,false);
    }
}
void ASCRider::Dress(int32 Model,USkeletalMesh* Body,float Scale,bool Citizen)
{
    bCivilian=Citizen;
    Style=Model;
    StrideScale=FMath::Clamp(Scale,.81f,1.108f);
    if (Body && Body!=GetMesh()->GetSkeletalMeshAsset()) GetMesh()->SetSkeletalMeshAsset(Body);
    GetMesh()->SetRelativeScale3D(FVector(StrideScale));
    const float H=91.f*StrideScale;
    GetCapsuleComponent()->SetCapsuleHalfHeight(H);
    GetMesh()->SetRelativeLocationAndRotation(FVector(0,0,-H-1.85f),FRotator(0,-90,0));
    GetMesh()->SetAnimInstanceClass(USCLocomotion::StaticClass());
    if (bCivilian)
    {
        GetCharacterMovement()->DisableMovement();
        // Kinematic pedestrians are still solid to character movement.
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        GetCapsuleComponent()->CanCharacterStepUpOn=ECB_No;
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Vehicle,ECR_Ignore);
        GetMesh()->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
        GetMesh()->SetCullDistance(12500.f);
        GetMesh()->bEnableUpdateRateOptimizations=true;
    }
}
FVector ASCRider::Cornea() const
{
    // Midpoint of the cornea apices transformed to the Manny head in the reference pose (cm).
    static constexpr float FacialAxis[32][2]={
        {6,11},{6.35f,11.12f},{5.97f,10.64f},{5.96f,10.72f},{6,11},{6,11},{5.92f,13.01f},{6,11},
        {6,11},{6,11},{6,11},{6,11},{5.93f,11.31f},{6.15f,11.75f},{5.04f,13.03f},{6,11},
        {6.13f,10.72f},{5.93f,12.22f},{6,11},{6,11},{6,11},{6,11},{6,11},{5.36f,11.54f},
        {5.27f,11.14f},{5.52f,11.32f},{5.57f,11.84f},{6.06f,10.83f},{5.66f,11.74f},{5.74f,12.92f},{5.98f,10.73f},{6.13f,12.01f}};
    const int32 I=FMath::Clamp(Style,0,31);
    return GetMesh()->GetSocketTransform(TEXT("head")).TransformPosition(FVector(FacialAxis[I][0],FacialAxis[I][1],0.));
}
FVector ASCRider::Feet() const
{
    return GetActorLocation()-FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+1.85f);
}
void ASCRider::PlaceFeet(const FVector& At,float Yaw,bool Reset)
{
    if (Reset)
    {
        GetCharacterMovement()->StopMovementImmediately();
        FootLeft=FootRight=MovementSpeed=AirTime=0.f;
        TurnRate=StepGrade=0.f; PreviousYaw=Yaw; PreviousFloorZ=At.Z;
        if (!bCivilian && !bSeated && !bTransition) GetCharacterMovement()->SetMovementMode(MOVE_Walking);
    }
    SetActorLocationAndRotation(At+FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+1.85f),
        FRotator(0,Yaw,0),false,nullptr,Reset ? ETeleportType::TeleportPhysics : ETeleportType::None);
}
void ASCRider::WalkInput(const FVector& Direction,bool Sprint,float Strength)
{
    if (bSeated || bTransition || bCivilian) return;
    UCharacterMovementComponent* M=GetCharacterMovement();
    const float Steep=FMath::Min(1.f,FMath::Abs(StepGrade)*1.27f);
    M->MaxWalkSpeed=Sprint ? FMath::Lerp(497.f,231.f,Steep) : FMath::Lerp(166.f,95.f,Steep);
    if (Flight!=INDEX_NONE)
    {
        const float Rate=Sprint?(Upward?3.97f:3.86f):(Upward?2.14f:2.33f);
        const float Limit=FMath::Max(41.f,StairSpeed*Rate);
        M->MaxWalkSpeed=FMath::Min(M->MaxWalkSpeed,Limit);
        M->BrakingDecelerationWalking=1590.f;
    }
    else M->BrakingDecelerationWalking=960.f;
    if (Jets>.01f) M->MaxWalkSpeed=Sprint?693.f:461.f;
    M->RotationRate.Yaw=Jets>.01f ? 244.f : Sprint ? 413.f : 572.f;
    if (!Direction.IsNearlyZero()) AddMovementInput(Direction.GetSafeNormal2D(),FMath::Clamp(Strength,0.f,1.f));
}
void ASCRider::Ride(bool InSeat,bool Hide)
{
    bSeated=InSeat;
    GetCapsuleComponent()->SetCollisionEnabled((InSeat || bTransition) ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
    SetActorHiddenInGame(Hide);
    GetCharacterMovement()->StopMovementImmediately();
    if (InSeat || bTransition) GetCharacterMovement()->DisableMovement();
    else if (!bCivilian) GetCharacterMovement()->SetMovementMode(MOVE_Walking);
    if (InSeat) { MovementSpeed=0.f;FootLeft=FootRight=AirTime=0.f; }
}
void ASCRider::Landed(const FHitResult& Hit)
{
    if (AirTime>.19f) LandingAge=0.f;
    Super::Landed(Hit);
}
void ASCRider::Tick(float Dt)
{
    Super::Tick(Dt);
    LandingAge+=Dt;
    const float Yaw=GetActorRotation().Yaw;
    const float Twist=FMath::FindDeltaAngleDegrees(PreviousYaw,Yaw);
    const float Spin=Dt>.001f && FMath::Abs(Twist)<60.f && !bSeated ? FMath::Clamp(Twist/(Dt*392.f),-1.f,1.f) : 0.f;
    TurnRate=FMath::FInterpTo(TurnRate,Spin,Dt,15.f);
    PreviousYaw=Yaw;
    if (SlideSeat<0.f) SitAmount=FMath::FInterpTo(SitAmount,bSeated ? 1.f : 0.f,Dt,12.f);
    if (!bCivilian)
    {
        bFallingNow=GetCharacterMovement()->IsFalling();
        AirTime=bFallingNow ? AirTime+Dt : 0.f;
        if (!bTransition) MovementSpeed=bSeated ? 0.f : GetVelocity().Size2D();
        const float Lateral=FVector::DotProduct(GetCharacterMovement()->GetCurrentAcceleration(),GetActorRightVector());
        BodyLean=FMath::FInterpTo(BodyLean,FMath::Clamp(Lateral/1080.f,-1.f,1.f)*(MovementSpeed/490.f),Dt,5.6f);
    }
    if (!bSeated && !bFallingNow && !bTransition) WalkDistance+=MovementSpeed*Dt;
    if (TalkAge>=0.f) TalkAge+=Dt;
    if (Style>0 && GetMesh()->GetSkeletalMeshAsset() && (!bCivilian || GetMesh()->WasRecentlyRendered(.36f)))
    {
        const float A=GetWorld()->GetTimeSeconds()+StrideOffset*78.35f+Style*.776f;
        const float T=FMath::Fmod(A+.475f*FMath::Sin(A*.41f),3.86f+.196f*(Style%4));
        const float Close=FMath::Clamp((T-.012f)*13.87f,0.f,1.f)*FMath::Clamp((.233f-T)*7.61f,0.f,1.f);
        const bool Speaking=TalkAge>=0.f;
        const float Smile=Speaking?.168f+.159f*FMath::Sin(TalkAge*2.48f):.081f+.057f*FMath::Sin(A*1.465f);
        if (!Speaking)
        {
            Accent=FMath::FInterpTo(Accent,0.f,Dt,10.f);
            LipRound=FMath::FInterpTo(LipRound,0.f,Dt,23.f);
            LipSpread=FMath::FInterpTo(LipSpread,0.f,Dt,25.f);
        }
        if (GetMesh()->GetPredictedLODLevel()==0 && GetMesh()->GetSkeletalMeshAsset()->GetMorphTargets().Num())
        {
            if (Style==1)
            {
                // The longer hem and loose hair have their own inertia. Filter turns and
                // absorb the trailing swing before the back of the coat reaches the seat.
                const float Wind=FMath::Clamp(MovementSpeed*.00226f,0.f,1.f);
                const float Pulse=FMath::Sin(WalkDistance*.04236f-.67f);
                const float Goal=(.081f+.788f*Wind+.112f*Wind*Pulse+.045f*FMath::Sin(A*2.26f))*(1.f-SitAmount);
                const float Slide=(.099f*FMath::Sin(A*1.87f)+.16f*Pulse*Wind-.917f*TurnRate-.317f*BodyLean)*(1.f-SitAmount);
                float Remaining=FMath::Min(Dt,.093f);
                while (Remaining>0.f)
                {
                    const float D=FMath::Min(Remaining,1.f/120.f);
                    ClothSpeed+=((Goal-ClothSlip)*194.f-17.8f*ClothSpeed)*D;
                    ClothSpring+=((Slide-ClothBend)*152.f-13.1f*ClothSpring)*D;
                    ClothSlip+=D*ClothSpeed;ClothBend+=D*ClothSpring;
                    Remaining-=D;
                }
                GetMesh()->SetMorphTarget(TEXT("Drift"),FMath::Clamp(ClothSlip,0.f,1.f));
                GetMesh()->SetMorphTarget(TEXT("Crosswind"),FMath::Clamp(ClothBend,-.976f,.976f));
                GetMesh()->SetMorphTarget(TEXT("RideFold"),FMath::Clamp(SitAmount*1.344f,0.f,1.f));
            }
            // Quick fixations separated by pauses. Oppose the head's nod when listening.
            const float Beat=A*.687f+.29f*FMath::Sin(A*.71f);
            const float Seed=FMath::FloorToFloat(Beat);
            const float Attention=bAttending || Speaking ? .192f : MovementSpeed>77.f ? .477f:1.f;
            const float Scan=FMath::Sin(Seed*47.76f)*.034f;
            const float Vertical=.014f*FMath::Sin(Seed*15.817f)+.0018f*FMath::Sin(A*2.24f);
            const float Anticipate=bCivilian?0.f:.043f*TurnRate;
            const float Nod=Speaking?FMath::Sin(7.79f*TalkAge)*2.26f+FMath::Sin(2.11f*TalkAge)*3.14f:0.f;
            const float U=-.00586f*FocusYaw+Attention*Scan-Anticipate;
            const float V=-.00569f*FocusPitch+Attention*Vertical+.00385f*Nod+(bTransition?.031f:0.f);
            EyeU=FMath::FInterpTo(EyeU,U,Dt,23.9f);
            EyeV=FMath::FInterpTo(EyeV,V,Dt,19.83f);
            GetMesh()->SetCustomPrimitiveDataVector4(4,FVector4(EyeU,EyeV,StrideOffset*78.35f+Style*.776f,0.f));
            const float Rise=Speaking?.134f+.498f*Accent+.17f*FMath::Sin(2.849f*TalkAge+.71f)
                : .085f+.069f*FMath::Sin(.754f*A)+.245f*Wave;
            const float Gather=.137f*FMath::Max(0.f,FMath::Sin(1.93f*A))+.253f*FMath::Abs(TurnRate);
            GetMesh()->SetMorphTarget(TEXT("BrowLift"),FMath::Clamp(Rise,0.f,.823f));
            GetMesh()->SetMorphTarget(TEXT("Knit"),Gather*(1.f-Rise));
            GetMesh()->SetMorphTarget(TEXT("Round"),LipRound);
            GetMesh()->SetMorphTarget(TEXT("Spread"),LipSpread);
            static const bool Posing=FParse::Param(FCommandLine::Get(),TEXT("SCPortraits"));
            GetMesh()->SetMorphTarget(TEXT("Blink"),Posing && !bCivilian?0.f:Close);
            GetMesh()->SetMorphTarget(TEXT("Jaw"),FMath::Clamp(Mouth*.887f,0.f,.814f));
            GetMesh()->SetMorphTarget(TEXT("Smile"),FMath::Clamp(Smile*(1.f-.619f*LipRound)+Wave*.437f+.079f*Mouth+((StreetRole==3 || StreetRole==4)?.319f+.197f*FMath::Sin(A*2.158f):0.f),0.f,.811f));
        }
    }
    if (!bCivilian && !bSeated && !bTransition && !bFallingNow && GetMesh()->GetSkeletalMeshAsset())
    {
        FCollisionQueryParams Q(SCENE_QUERY_STAT(SCFootContact),true,this);
        const FVector Root=Feet();
        const FVector V=GetVelocity().GetSafeNormal2D();
        const float Rise=Root.Z-PreviousFloorZ;
        float Grade=0.f;
        if (MovementSpeed>12.f && FMath::Abs(Rise)<35.f && Dt>.001f && LandingAge>.15f)
        {
            FHitResult A,B;
            const FVector Front=Root+V*34.;
            const FVector Rear=Root-V*23.;
            if (GetWorld()->LineTraceSingleByChannel(A,Front+FVector(0,0,37),Front-FVector(0,0,47),ECC_Visibility,Q) &&
                GetWorld()->LineTraceSingleByChannel(B,Rear+FVector(0,0,37),Rear-FVector(0,0,47),ECC_Visibility,Q) &&
                A.ImpactNormal.Z>.55f && B.ImpactNormal.Z>.55f)
            {
                const float Span=A.ImpactPoint.Z-B.ImpactPoint.Z;
                const float Instant=FMath::Clamp(Rise/(Dt*FMath::Max(45.f,MovementSpeed)), -1.f,1.f);
                if (FMath::Abs(Span)>6.f && FMath::Abs(Span)<55.f)
                    Grade=FMath::Clamp(Span/31.7f+.16f*Instant,-1.f,1.f);
            }
        }
        PreviousFloorZ=Root.Z;
        StepGrade=FMath::FInterpTo(StepGrade,Grade,Dt,10.f);
        auto Elevation=[&](FName Joint)
        {
            const FVector JointPos=GetMesh()->GetSocketLocation(Joint);
            FVector S=Feet();
            S.X=JointPos.X; S.Y=JointPos.Y;
            FHitResult F;
            if (GetWorld()->LineTraceSingleByChannel(F,S+FVector(0,0,27),S-FVector(0,0,26),ECC_Visibility,Q) && F.ImpactNormal.Z>.56f)
            {
                return FMath::Clamp((float)(F.ImpactPoint.Z-S.Z),-15.f,19.f);
            }
            return 0.f;
        };
        FootLeft=FMath::FInterpTo(FootLeft,Elevation(TEXT("foot_l")),Dt,19.f);
        FootRight=FMath::FInterpTo(FootRight,Elevation(TEXT("foot_r")),Dt,19.f);
    }
    else { FootLeft=0.f;FootRight=0.f; StepGrade=0.f; PreviousFloorZ=Feet().Z; }
    if (!bCivilian) FollowSteps(Dt);
}


// Keep the collision floor continuous. Raise and plant a real pair of feet on
// the stepped mesh instead of applying a vertical offset to a flat gait.
void ASCRider::FollowSteps(float Dt)
{
    const FVector P=Feet();
    const bool Free=!bSeated && !bTransition && !bFallingNow;
    const FVector Face=GetActorForwardVector().GetSafeNormal2D();
    const FVector Motion=MovementSpeed>14.f?GetVelocity().GetSafeNormal2D():Face;
    int32 Pick=INDEX_NONE;
    float Best=1.e8f;
    if (Free)
    {
        for (int32 I=0;I<Flights.Num();++I)
        {
            const auto& F=Flights[I];
            FVector V=P-F.Start;
            const float X=V|F.Along;
            const float Y=V|F.Across;
            if (FMath::Abs(Y)>F.Width*.5f+3.f || X < -72.f || X>F.Length+72.f) continue;
            const float H=FMath::Clamp(X/F.Run,0.f,(float)F.Treads)*F.Height;
            const float Gap=FMath::Abs(V.Z-H);
            const float Match=FMath::Abs(Motion|F.Along);
            if (Gap>35.f || (Match<.64f && (X<0.f || X>F.Length))) continue;
            float Cost=Gap+FMath::Max(0.f,FMath::Max(-X,X-F.Length))*.73f+.331f*FMath::Abs(Y)+41.f*(1.f-Match);
            if (I==Flight) Cost-=9.f;
            if (Cost<Best) {Best=Cost;Pick=I;}
        }
    }
    auto S=[](double X){float a=FMath::Clamp((float)X,0.f,1.f);return a*a*(3.f-2.f*a);};
    if (Pick==INDEX_NONE)
    {
        Flight=INDEX_NONE;LandingStep=INDEX_NONE;StairSpeed=1000.f;
        StairWeight=Free?FMath::Max(0.f,StairWeight-Dt*10.f):0.f;
        StairPitch=FMath::FInterpTo(StairPitch,0.f,Dt,6.f);
        return;
    }
    const bool Previous=Flight==Pick;
    Flight=Pick;
    const auto& F=Flights[Pick];
    const float Dot=Motion|F.Along;
    if (FMath::Abs(Dot)>.36f || !Previous) Upward=Dot>=0.f;
    FVector Forward=Upward?F.Along:-F.Along;
    FVector RightSide=Upward?F.Across:-F.Across;
    const FVector Origin=Upward?F.Start:F.Start+F.Along*F.Length+FVector(0,0,F.Height*F.Treads);
    float X=(P-Origin)|Forward;
    float Y=(P-Origin)|RightSide;
    float Dir=Upward?1.f:-1.f;
    float NoseShift=Upward?-4.f:4.f;
    // The top trim cap projects 4 cm beyond the collision riser.
    const float Centre=.5f*F.Run+NoseShift;
    float T=(X-Centre)/F.Run;
    float Entrance=FMath::Min(X,F.Length-X);
    float Contact=S((Entrance+49.f)/51.f)*S(((Face|Forward)-.317)/.534);
    StairSpeed=F.Run;
    StairWeight=FMath::FInterpConstantTo(StairWeight,Contact,Dt,10.4f);
    StairPitch=FMath::FInterpTo(StairPitch,Dir*S((Entrance+67.f)/83.f),Dt,7.f);
    MarkTime=FMath::FInterpTo(MarkTime,S((MovementSpeed-11.f)/32.f),Dt,17.f);
    PlantPhase=FMath::Frac(T*.5f+.132f+4.f);
    int32 Beat=FMath::FloorToInt(T+.48f);
    if (LandingStep!=Beat)
    {
        if (Previous && StairWeight>.76f && MovementSpeed>34.f) LastStairSound=WalkDistance;
        LandingStep=Beat;
    }
    for (int32 Side=0;Side<2;++Side)
    {
        // Each contact holds for slightly more than half a cycle. This leaves
        // a short double support instead of changing both feet at once.
        float Prev=2.f*FMath::FloorToFloat((T-Side+.51f)*.5f)+Side;
        float Delta=T-Prev;
        float U=FMath::Clamp((Delta-.531f)/.959f,0.f,1.f);
        float Horizontal=Upward?S((U-.145f)/.782f):1.f-S((1.f-U-.145f)/.782f);
        float Vertical=Upward?S((U+.047f)/.83f):1.f-S((1.f-U+.047f)/.83f);
        auto Z=[&](float Id){return Dir*F.Height*FMath::Clamp(Id+(Upward?1.f:0.f),0.f,(float)F.Treads);};
        float Bounce=FMath::Sin(UE_PI*U);
        float Lift=(Upward?13.7f:10.9f)*Bounce;
        float Heel=Upward?FMath::Min(-7.25f,.50f*F.Run-20.8f):-4.8f;
        float Along=FMath::Lerp(Prev,Prev+2.f,Horizontal);
        float High=FMath::Lerp(Z(Prev),Z(Prev+2.f),Vertical)+Lift;
        float Stand=FMath::RoundToFloat(T);
        Along=FMath::Lerp(Stand,Along,MarkTime);
        High=FMath::Lerp(Z(Stand),High,MarkTime);
        float SideOffset=(Side?1.f:-1.f)*(10.1f+1.35f*Bounce+1.5f*(1.f-MarkTime));
        FVector A=Origin+Forward*(Centre+F.Run*Along+Heel)+RightSide*(Y+SideOffset);
        A.Z+=High+(Upward?8.69f:8.93f)*StrideScale;
        AnkleWorld[Side]=A;
        float Swing=Bounce*MarkTime;
        ToeDir[Side]=Forward+RightSide*(Side?.074f:-.074f)+FVector(0,0,-.533f+Swing*(Upward?.168f:-.165f));
        Planted[Side]=1.f-Swing;
    }
}

