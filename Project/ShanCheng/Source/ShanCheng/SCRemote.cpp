// Two persistent bodies in the same world. Only input and camera ownership travel.
// Positions in the journal use metres like the rest of the authored level.
#include "SCRiver.h"
#include "Camera/CameraActor.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
using namespace SCX;

void FSCRiver::UnbindJets()
{
    if (BootPoseUpdate.IsValid() && IsValid(Relay) && IsValid(Relay->GetMesh()))
        Relay->GetMesh()->UnregisterOnBoneTransformsFinalizedDelegate(BootPoseUpdate);
    BootPoseUpdate.Reset();
}

bool FSCRiver::AtHome() const
{
    if (!Hero) return false;
    const FVector D=Hero->Feet()-Pos(Child(Play,TEXT("home")));
    return FMath::Abs(D.X)<431. && D.Y>-290. && D.Y<506. && FMath::Abs(D.Z)<294.;
}

void FSCRiver::ActivateStation(const Obj& Save)
{
    if (!HasRobot() || !Pilot || !Bodies.FindRef(32)) return;
    auto Flat=Child(Play,TEXT("home"));
    if (!Flat) return;
    if (!Relay)
    {
        FActorSpawnParameters Params;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        Relay=W->SpawnActor<ASCRider>(ASCRider::StaticClass(),Pos(Flat,TEXT("parked"))+FVector(0,0,92),FRotator::ZeroRotator,Params);
        if (!Relay) return;
        Relay->Dress(32,Bodies[32],Scales.FindRef(1),false);
        Relay->Flights=Pilot->Flights;
        BootPoseUpdate=Relay->GetMesh()->RegisterOnBoneTransformsFinalizedDelegate(
            FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateRaw(this,&FSCRiver::JetsAfterPose));
    }
    auto Stand=[&](ASCRider* Rider,const TCHAR* Key,FVector P,float Facing)
    {
        const auto& A=Items(Save,Key);
        if (A.Num()==4)
        {
            const auto T=Triple(A);
            const double Y=A[3]->AsNumber();
            if (!T.ContainsNaN() && FMath::IsFinite(Y) && T.Z>-2410. && T.Z<14500. && T.X>-41499. && T.X<49199. && T.Y>-15099. && T.Y<30399.)
            {
                P=T;Facing=float(Y);
            }
        }
        Rider->PlaceFeet(P,Facing);
        Rider->GetCharacterMovement()->StopMovementImmediately();
        Rider->GetCharacterMovement()->DisableMovement();
        Rider->bFallingNow=false;
        Rider->GetCapsuleComponent()->CanCharacterStepUpOn=ECB_No;
    };
    Stand(Pilot,TEXT("pilot_at"),Pos(Flat),Number(Flat,TEXT("yaw"),-90.73));
    Stand(Relay,TEXT("unit_at"),Pos(Flat,TEXT("parked")),-63.);
    if (auto* StandIn=Sets.FindRef(TEXT("Move_robot"))) StandIn->SetVisibility(false);
    LastPilot=Pilot->Feet();LastRobot=Relay->Feet();
    LastPilotYaw=Pilot->GetActorRotation().Yaw;LastRobotYaw=Relay->GetActorRotation().Yaw;
    JetTimer=0.f;JetRest=FMath::Clamp(float(Number(Save,TEXT("jet_recharge"),0.)),0.f,4.f);
    Form(Flag(Save,TEXT("v01")),false);
    if (!Save)
    {
        FadeRelay=.57f;
        Hint(TEXT("当晚  ·  回声电台的家"),TEXT("B   连入 Vanso V01    /    她留在家里，机器人在总部待命"),8.1f);
        Fire(1,TEXT("v01"),.51f,.86f);
        WriteState();
    }
}

void FSCRiver::ArchiveStation(const Obj& Save)
{
    if (!Pilot || !Relay || !HasRobot() || !Save) return;
    Save->SetBoolField(TEXT("v01"),bRobot);
    Save->SetNumberField(TEXT("jet_recharge"),JetTimer>0.f?4.f:JetRest);
    if (!Car && !Crossing && LiftTime<0.f && Hero && Hero->GetCharacterMovement()->IsMovingOnGround() && JetTimer<=0.f)
    {
        (bRobot?LastRobot:LastPilot)=Hero->Feet();
        (bRobot?LastRobotYaw:LastPilotYaw)=Hero->GetActorRotation().Yaw;
    }
    auto Put=[&](const TCHAR* Key,const FVector& P,float Facing)
    {
        List A;
        for (double Component:{P.X/100.,P.Y/100.,P.Z/100.,double(Facing)}) A.Add(MakeShared<FJsonValueNumber>(Component));
        Save->SetArrayField(Key,A);
    };
    Put(TEXT("pilot_at"),LastPilot,LastPilotYaw);
    Put(TEXT("unit_at"),LastRobot,LastRobotYaw);
}

void FSCRiver::Form(bool Online,bool Announce)
{
    if (!Hero || !Pilot || !Relay || !HasRobot()) return;
    if (Car || Crossing || (Announce && (Hero->GetCharacterMovement()->IsFalling() || JetTimer>0.f || bJetFall)))
    {
        if (Announce) Hint(TEXT("暂时无法切换遥控"),Car?TEXT("F   先下车"):TEXT("请先安全着地"),2.1f);
        return;
    }
    auto* Next=Online?Relay:Pilot;
    if (Hero!=Next)
    {
        (bRobot?LastRobot:LastPilot)=Hero->Feet();
        (bRobot?LastRobotYaw:LastPilotYaw)=Hero->GetActorRotation().Yaw;
        Hero->StopJumping();
        Hero->GetCharacterMovement()->StopMovementImmediately();
        Hero->GetCharacterMovement()->DisableMovement();
        Hero->ConsumeMovementInputVector();
        Hero->FocusPitch=Hero->FocusYaw=Hero->LookYaw=0;
        Hero->bAttending=false;
        Hero->MovementSpeed=0.f;
        Hero->SetActorRotation(FRotator(0.,Hero->GetActorRotation().Yaw,0.));
        Hero=Next;
    }
    bRobot=Online;
    if (PC->GetPawn()!=Hero) PC->Possess(Hero);
    PC->SetViewTarget(Camera);
    Hero->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
    Hero->GetCharacterMovement()->StopMovementImmediately();
    Hero->ConsumeMovementInputVector();
    Hero->WalkDistance=0; HeroStep=0; JetView=0.f;
    Yaw=Hero->GetActorRotation().Yaw;Pitch=AtHome()?-8.f:-11.f;
    RecenterTime=.28f;Zoom=1.f;bCut=true;PassBias=0.f;Passing=INDEX_NONE;
    Nearby={};Area.Reset();
    if (auto* Display=Sets.FindRef(TEXT("Move_robot"))) Display->SetVisibility(false);
    if (Announce)
    {
        FadeRelay=.285f;
        Hint(Online?TEXT("Vanso V01  ·  远程连线"):TEXT("已断开  ·  回声电台"),
            Online?TEXT("按住空格喷气   WASD 飞行   松开降落   B 断开"):TEXT("V01 原地待命    B  继续遥控"),4.8f);
        Fire(1,TEXT("v01"),.463f,Online?1.044f:.782f);
        WriteState();
    }
    UE_LOG(LogTemp,Display,TEXT("SC Relay online=%d pilot=%s unit=%s distance=%.2fm controller=%d"),(int)bRobot,
        *Pilot->Feet().ToString(),*Relay->Feet().ToString(),FVector::Dist(Pilot->Feet(),Relay->Feet())*.01,int(PC->GetPawn()==Next));
}
void FSCRiver::RelayStep(float Dt)
{
    if (FadeRelay>0.f)
    {
        FadeRelay=FMath::Max(0.f,FadeRelay-Dt);
        if (LiftTime<0.f && PhotoTime<0.f && TrialTime<0.f) Black=Ease(FadeRelay/.283f);
    }
    if (!HasRobot() || !Relay || !Pilot) return;
    if (JetTimer<=0.f && !Relay->GetCharacterMovement()->IsFalling())
        JetRest=FMath::Max(0.f,JetRest-Dt);
    if (Car || Crossing || LiftTime>=0.f || JetTimer>0.f || !Hero->GetCharacterMovement()->IsMovingOnGround()) return;
    (bRobot?LastRobot:LastPilot)=Hero->Feet();
    (bRobot?LastRobotYaw:LastPilotYaw)=Hero->GetActorRotation().Yaw;
}


// Fixed burn with closed-loop vertical thrust. CharacterMovement remains in
// Falling, so its normal swept capsule, ceiling, ledge and landing behaviour
// stay authoritative. A timed ignition requires ground contact.
void FSCRiver::JetStep(float Dt)
{
    if (!Relay || Hero!=Relay || !bRobot || !HasRobot()) return;
    UCharacterMovementComponent* M=Relay->GetCharacterMovement();
    const bool Free=Panel==Screen::World && !Pad.Reset && !Car && !Crossing && LiftTime<0.f && PhotoTime<0.f &&
        TrialTime<0.f && !bGrantV01 && !bGettingParcel && LeanIn<0.f && !Hero->bSeated && !Hero->bTransition;
    bool Fired=false;
    if (Pad.Jump && !Pad.Robot && Free && M->IsMovingOnGround() && JetTimer<=0 && !bJetFall)
    {
        if (JetRest>.01f)
        {
            Hint(TEXT("V01  ·  喷口冷却中"),FString::Printf(TEXT("%.1f 秒后可再次点火"),JetRest),1.1f);
        }
        else
        {
            // Check the space directly above the body before firing in a room or under an eave.
            const FVector P=Relay->GetActorLocation();
            const auto* Body=Relay->GetCapsuleComponent();
            FCollisionQueryParams Q(SCENE_QUERY_STAT(SCJetRoof),false,Relay);
            FHitResult Roof;
            const FCollisionShape Shell=FCollisionShape::MakeCapsule(Body->GetScaledCapsuleRadius()-.6f,Body->GetScaledCapsuleHalfHeight()-2.f);
            const bool Tight=W->SweepSingleByChannel(Roof,P,P+FVector(0,0,81.),FQuat::Identity,ECC_Pawn,Shell,Q);
            if (AtHome() || InStudio() || (Tight && Roof.ImpactNormal.Z<-.1))
            {
                Hint(TEXT("V01  ·  上方净空不足"),TEXT("到室外开阔处，按住空格起飞"),2.6f);
            }
            else
            {
                JetTimer=3.25f;JetStartZ=Relay->Feet().Z;JetPulse=0.f;
                M->SetMovementMode(MOVE_Falling);
                M->Velocity.Z=318.f;
                Relay->bFallingNow=true;
                Fired=true;
                Fire(23,TEXT("jetup"),.65f,1.f);
                Fire(22,TEXT("jetair"),.053f,.85f,true);
                UE_LOG(LogTemp,Display,TEXT("SC Jet ignition bottom=%s"),*Relay->Feet().ToString());
            }
        }
    }
    if (JetTimer>0.f)
    {
        JetTimer=FMath::Max(0.f,JetTimer-Dt);
        if (!Free || (!Pad.Hold && !Fired) || !M->IsFalling() || JetTimer<=0.f)
        {
            JetTimer=0.f;
            JetRest=4.f;
            bJetFall=true;
            M->Velocity.Z=FMath::Min(M->Velocity.Z,118.);
            UE_LOG(LogTemp,Display,TEXT("SC Jet glide ascent=%.1f remaining=%d"),Relay->Feet().Z-JetStartZ,int(Pad.Hold));
        }
        else
        {
            const float Gap=JetStartZ+457.f-Relay->Feet().Z;
            const float Target=FMath::Clamp(3.87f*Gap+10.f*FMath::Sin(Age*3.9f),-148.f,394.f);
            M->GravityScale=.072f;
            M->AirControl=1.f;
            M->FallingLateralFriction=2.45f;
            M->BrakingDecelerationFalling=535.f;
            M->Velocity.Z=FMath::FInterpTo(float(M->Velocity.Z),Target,Dt,9.2f)+Dt*69.f;
            JetPulse=FMath::FInterpTo(JetPulse,1.f,Dt,15.f);
        }
    }
    if (bJetFall)
    {
        if (M->IsFalling())
        {
            M->AirControl=.78f;
            M->GravityScale=1.036f;
            const float Speed=M->Velocity.Z;
            if (Speed< -347.f) M->Velocity.Z=FMath::FInterpTo(Speed,-335.f,Dt,15.f);
            // A final counterpulse near the ground settles the feet visibly.
            FHitResult Hit;
            FCollisionQueryParams Q(SCENE_QUERY_STAT(SCJetFloor),false,Relay);
            const auto P=Relay->Feet()+FVector(0,0,9.);
            const bool Near=Speed<-142.f && W->LineTraceSingleByChannel(Hit,P,P-FVector(0,0,129.),ECC_Visibility,Q) && Hit.ImpactNormal.Z>.63f;
            if (Near && Speed< -291.f) M->Velocity.Z=FMath::FInterpTo(float(M->Velocity.Z),-188.f,Dt,9.71f);
            JetPulse=FMath::FInterpTo(JetPulse,Near?.704f:.183f,Dt,10.f);
        }
        else
        {
            bJetFall=false;JetPulse=0.f;
            M->GravityScale=1.19f;M->AirControl=.38f;M->FallingLateralFriction=0.f;M->BrakingDecelerationFalling=0;
            StopSound(22); Fire(23,TEXT("jetdown"),.61f,1.f);
            UE_LOG(LogTemp,Display,TEXT("SC Jet touchdown bottom=%s"),*Relay->Feet().ToString());
        }
    }
    Relay->Jets=(JetTimer>0.f || bJetFall)?FMath::Clamp(.37f+JetPulse*.63f,0.f,1.f):0.f;
}
