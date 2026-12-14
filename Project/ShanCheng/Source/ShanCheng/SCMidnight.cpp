#include "SCRiver.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"

using namespace SCX;
using SCNight::Beat;
namespace SCNight
{
static FString Letter(bool Automated)
{
    if (!Automated) return FPaths::ProjectSavedDir()/TEXT("SaveGames/Yusu001.txt");
    static const FString Trial=FGuid::NewGuid().ToString(EGuidFormats::Digits);
    return FPaths::ProjectSavedDir()/TEXT("Automation")/(TEXT("YS_")+Trial+TEXT(".txt"));
}
static constexpr float OfficeZ=13875.405f;
static FVector Origin(int32 I)
{
    return I==0?FVector(3274.29,10977.55,OfficeZ):I==1?FVector(4121.,9038.1,4114.53):FVector(10139.,-243.4,33.4);
}
static FVector Machine(int32 I)
{
    return I==0?FVector(3511.,10817.,OfficeZ):I==1?FVector(4600.,8915.,4111.):FVector(11426.,-284.,33.8);
}
static void Place(ASCRider* Pawn,FVector Location,float Direction)
{
    Pawn->PlaceFeet(Location,Direction);
    Pawn->LookYaw=0.f;Pawn->FocusYaw=0.f;Pawn->FocusPitch=0.f;
    Pawn->bAttending=false;Pawn->TalkAge=-1.f;
}
static bool Follow(SCNight::Beat P)
{
    return P==Beat::Office || P==Beat::Plaza || P==Beat::Quay;
}
static void Marker(FSCRiver& G,bool Show)
{
    if (auto* M=G.Sets.FindRef(TEXT("Move_Midnight"))) M->SetVisibility(Show,true);
}
}
bool FSCRiver::StartMidnight()
{
    if (Chase.Active() || bRobot || bRemoteDemo || Car || Crossing || Panel!=Screen::World ||
        Transfer>=0.f || bGettingParcel || TrialTime>=0.f || LiftTime>=0.f || PhotoTime>=0.f ||
        Watch>=0.f || Hero->bFallingNow)
    {
        Hint(TEXT("午夜来电"),TEXT("结束当前操作，回到地面步行时按 X"),3.f);
        UE_LOG(LogTemp,Display,TEXT("SC Midnight busy lift=%.1f transfer=%.1f watch=%.1f falling=%d"),LiftTime,Transfer,Watch,Hero->bFallingNow);
        return false;
    }
    if (!Bodies.Contains(33) || Items(Play,TEXT("midnight")).Num()<33)
    {
        Hint(TEXT("午夜来电"),TEXT("未找到章节资源"));
        UE_LOG(LogTemp,Error,TEXT("SC Missing midnight pack"));return false;
    }
    FActorSpawnParameters Spawn;
    Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Pawn=W->SpawnActor<ASCRider>(ASCRider::StaticClass(),SCNight::Machine(0)+FVector(0,0,92.),FRotator::ZeroRotator,Spawn);
    if (!Pawn) return false;
    Chase=SCNight::Story();
    auto& S=Chase;
    S.Unit=Pawn;
    S.Back=Hero->Feet();S.BackAngle=Hero->GetActorRotation().Yaw;
    S.Hour=Hour;S.Climate=Climate;S.ViewYaw=Yaw;S.ViewPitch=Pitch;S.ViewZoom=Zoom;
    S.Hidden=bHideHUD;S.Help=bHelp;
    {
        FString Memory;
        if (FFileHelper::LoadFileToString(Memory,*SCNight::Letter(bAuto)))
            S.Memory=FMath::Clamp(FCString::Atoi(*Memory),0,3);
    }
    Pawn->Dress(33,Bodies.FindRef(33),Scales.FindRef(33),true);
    Pawn->SetActorEnableCollision(false);
    Pawn->GetMesh()->bEnableUpdateRateOptimizations=false;
    Pawn->GetMesh()->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Pawn->GetMesh()->SetCastShadow(true);
    S.Eye=NewObject<UPointLightComponent>(Pawn);
    S.Eye->SetMobility(EComponentMobility::Movable);
    S.Eye->SetIntensityUnits(ELightUnits::Lumens);
    S.Eye->SetLightColor(FLinearColor(1.f,.014f,.004f));
    // The strip emits light itself. A specular hotspot on its smoked
    // cover would otherwise read as a second eye.
    S.Eye->SetAttenuationRadius(64.f);S.Eye->SetSourceRadius(1.8f);
    S.Eye->SetSpecularScale(0.f);
    S.Eye->SetCastShadows(false);S.Eye->SetVolumetricScatteringIntensity(.061f);
    S.Eye->SetIntensity(0.f);S.Eye->RegisterComponent();Pawn->AddInstanceComponent(S.Eye);
    bHideHUD=false;bHelp=false;NoticeLeft=0.f;LineLeft=0.f;Black=0.f;Flash=0.f;Nearby=Target();
    Hour=0;Climate=1;SetWeather(.01f,true);
    S.Bot=SCNight::Machine(0);S.Facing=(SCNight::Origin(0)-S.Bot).Rotation().Yaw;
    SCNight::Place(Pawn,S.Bot,S.Facing);
    SCNight::Place(Hero,SCNight::Origin(0),166.f);
    Yaw=166.f;Pitch=-9.f;Zoom=.94f;RecenterTime=0.f;
    for (int32 I:{0,18,21}) StopSound(I);
    Shouter=-1;AmbientDelay=13.f;
    NightBeat(Beat::Ring);
    Fire(25,TEXT("ys_air"),.32f,1.f,true);
    Fire(26,TEXT("ys_call"),.61f);
    UE_LOG(LogTemp,Display,TEXT("SC Midnight entered hero=%d model=%d independent=%d archive=%d at=%s"),
        Hero->Style,Pawn->Style,bMidnightDemo,S.Memory,*S.Back.ToString());
    return true;
}
void FSCRiver::FinishMidnight()
{
    auto& S=Chase;
    if (!S.Active()) return;
    for (int32 I=24;I<=32;++I) StopSound(I);
    if (IsValid(S.Unit)) S.Unit->Destroy();
    SCNight::Marker(*this,false);
    SCNight::Place(Hero,S.Back,S.BackAngle);
    Hero->Mouth=Hero->LipSpread=Hero->LipRound=Hero->Accent=0.f;
    Yaw=S.ViewYaw;Pitch=S.ViewPitch;Zoom=S.ViewZoom;Hour=S.Hour;Climate=S.Climate;
    bHideHUD=S.Hidden;bHelp=S.Help;SetWeather(.01f,true);
    Flash=0.f;Black=0.f;Shake=0.f;LocationTime=0.f;RecenterTime=0.f;
    Pad=Control();bCut=true;AmbientDelay=6.f;
    UE_LOG(LogTemp,Display,TEXT("SC Midnight leave ending=%d time=%.2f resets=%d pulses=%d slot=%d pos=%s"),
       S.Ending,S.Seconds,S.Retry,S.Used,S.Memory,*S.Back.ToString());
    Chase=SCNight::Story();
    Hint(TEXT("已断开午夜来电"),bMidnightDemo?TEXT("X   重接来电     Esc   退出临时试玩"):TEXT("已回到出发位置。按 X 再次接听。"),4.f);
}
void FSCRiver::NightSave()
{
    auto& S=Chase;
    S.Memory|=1<<FMath::Clamp(S.Ending,0,1);
    const FString Dest=SCNight::Letter(bAuto),Tmp=Dest+TEXT(".tmp");
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(Dest),true);
    if (!FFileHelper::SaveStringToFile(FString::FromInt(S.Memory),*Tmp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM) ||
        !IFileManager::Get().Move(*Dest,*Tmp,true,false,false,true))
    {
        UE_LOG(LogTemp,Warning,TEXT("SC Midnight ending not saved"));
        S.bWrote=false;
    }
    else if (bAuto)
    {
        FString Value;
        S.bWrote=FFileHelper::LoadFileToString(Value,*Dest) && Value==FString::FromInt(S.Memory);
        UE_LOG(LogTemp,Display,TEXT("SC Midnight QA ending readback verified=%d memory=%d"),S.bWrote,S.Memory);
    }
    else S.bWrote=true;
}
void FSCRiver::NightVoice(int32 Line)
{
    auto& S=Chase;
    auto J=ChildAt(Play,TEXT("midnight"),Line);
    if (!J) return;
    const FString Code=Str(J,TEXT("role"));
    S.Speaker=Code==TEXT("R")?TEXT("鱼酥001"):Code==TEXT("H")?TEXT("回声电台"):Code==TEXT("F")?
        TEXT("来电  /  2066"):Code==TEXT("C")?TEXT("杨师傅"):TEXT("江边的声音");
    const FString Name=Str(J,TEXT("clip"));
    const float Length=Fire(24,Name,Code==TEXT("R")?.825f:.803f);
    S.SpeakLeft=FMath::Max(float(Number(J,TEXT("duration"))),Length)+.093f;
    S.Sub=Str(J,TEXT("text")); S.VO=Line;S.Serial++;
    UE_LOG(LogTemp,Display,TEXT("SC Midnight voice %d duration=%.3f %s"),Line,Length,*S.Sub);
}
void FSCRiver::NightBeat(Beat Phase)
{
    auto& S=Chase;
    S.Phase=Phase;S.Time=0.f;S.Shot=-1;S.VO=-1;S.Lines.Reset();S.After=.18f;
    S.SpeakLeft=0.f;S.Sub.Reset();S.Speaker.Reset();
    S.bRear=false;S.bFlip=false;Black=0.f;Shake=0.f;bCut=true;
    StopSound(24);StopSound(27);StopSound(28);
    if (!SCNight::Follow(Phase))
    {
        S.Unit->MovementSpeed=0.f;Hero->GetCharacterMovement()->StopMovementImmediately();
        Hero->StopJumping();
    }
    switch(Phase)
    {
    case Beat::Call:
        S.Lines={0,2,3,4,5,6};Fire(26,TEXT("ys_carrier"),.53f);break;
    case Beat::Office: S.Lines={7};break;
    case Beat::Eleven:
        S.Lines={8,9};S.After=.82f;
        Fire(26,TEXT("ys_lift"),.64f);break;
    case Beat::Plaza:
        S.After=1.34f;S.Lines={11};break;
    case Beat::River:
        S.Lines={13,14};S.After=.94f;Fire(26,TEXT("ys_lift"),.61f);break;
    case Beat::Quay: S.Lines={15};S.After=1.18f;break;
    case Beat::LastCall:
        S.Lines={16,17,18};S.FinalCount=10.f;S.Ready=false;
        Fire(26,TEXT("ys_carrier"),.7f);break;
    case Beat::Finale:
        if (S.Ending==0)
        {
            S.Lines={19,20,21,22,30};
            Fire(30,TEXT("ys_voices"),.54f);
        }
        else {S.Lines={23,24,29};Fire(26,TEXT("ys_echo"),.59f);}
        break;
    case Beat::Rewind:
        ++S.Retry;S.bCaughtOnce=true;S.Lines={S.Retry%3==1?25:S.Retry%3==2?26:32};
        Fire(26,TEXT("ys_loop"),.62f);
        break;
    case Beat::End: S.bWon=true;NightSave();break;
    default:break;
    }
    UE_LOG(LogTemp,Display,TEXT("SC Midnight phase=%d stage=%d attempt=%d hero=%s unit=%s"),int32(Phase),S.Stage,S.Retry,*Hero->Feet().ToString(),*S.Bot.ToString());
}
void FSCRiver::NightStage(int32 StageNumber,bool Restart)
{
    auto& S=Chase; S.Stage=StageNumber;
    S.Start=SCNight::Origin(S.Stage);S.Bot=SCNight::Machine(S.Stage);
    S.Course.Reset();S.Trail.Reset();S.Index=0;S.Speed=0.f;S.Stride=0.f;S.Near=0.f;
    S.Cool=0.f;S.Lock=0.f;S.TurnHold=0.f;S.Progress=0.f;S.bPulse=false;
    S.bWarned=false;S.bWarnedClose=false;S.bStation=false;S.bShout=false;
    S.LastSecond=0;S.Ready=false;S.FinalCount=10.f;S.bWrote=false;
    S.Lead=S.Stage==0?2.7f:S.Stage==1?2.55f:2.2f;
    S.Siren=0.f;S.Brink=.2f;S.Card=0.f;S.Ending=-1;
    auto Node=[&](double X,double Y,double Z){S.Course.Add(FVector(X,Y,Z)*100.);};
    if (S.Stage==0)
    {
        Node(30.55,110.26,138.75405);Node(28.98,110.32,138.75405);
        Node(26.29,110.62,138.75405);Node(25.166,113.099,138.75405);
    }
    else if (S.Stage==1)
    {
        Node(46.,89.75,41.12);Node(46.,73.31,40.98);Node(46.,62.25,40.56);
        Node(69.12,62.26,40.56);Node(78.80,63.28,40.56);Node(83.82,64.666,40.56);
        Node(88.22,64.2,40.56);Node(95.07,62.25,40.56);Node(100.435,62.25,40.56);
        Node(100.44,48.13,40.56);Node(100.408,45.85,40.56);
    }
    else
    {
        Node(110.11,-2.94,.34);Node(125.47,-3.,.34);Node(147.56,-2.96,.34);Node(175.20,-2.07,.34);
    }
    S.Beacon=S.Course[0];S.Range=float(FVector::Dist2D(S.Beacon,S.Start));
    S.Facing=(S.Start-S.Bot).Rotation().Yaw;
    S.Gap=FVector::Dist2D(S.Start,S.Bot);
    Yaw=(S.Beacon-S.Start).Rotation().Yaw;Pitch=-10.f;Zoom=.924f;
    RecenterTime=0.f;PassBias=0.f;Passing=-1;
    SCNight::Place(Hero,S.Start,Yaw);
    SCNight::Place(S.Unit,S.Bot,S.Facing);
    S.Trail.Add(S.Start);
    SCNight::Marker(*this,S.Stage==2);
    if (!Restart && S.Stage!=0) NightBeat(S.Stage==1?Beat::Eleven:Beat::River);
    else
    {
        NightBeat(S.Stage==0?Beat::Office:S.Stage==1?Beat::Plaza:Beat::Quay);
        if (Restart)
        {
            S.Lead+=.75f;S.Lines.Reset();
            if (S.Stage>0) S.Lines={31};
        }
    }
    Fire(25,TEXT("ys_chase"),.27f,1.f,true);
    Fire(29,TEXT("ys_return"),S.Stage==0?.64f:.405f);
}
void FSCRiver::NightAudio(float Dt)
{
    auto& S=Chase;
    S.SpeakLeft-=Dt;
    if (S.SpeakLeft<=0.f)
    {
        S.After-=Dt;
        if (!S.Lines.IsEmpty() && S.After<=0.f)
        {
            const int32 Next=S.Lines[0];
            S.Lines.RemoveAt(0);
            if (Next==29) Fire(26,TEXT("ys_call"),.38f);
            if (Next==5 || Next==8) Fire(29,TEXT("ys_return"),Next==5?.33f:.59f);
            NightVoice(Next);
            S.After=Next==2?.76f:Next==17?.61f:Next==24?1.23f:.208f;
        }
    }
    if (Channels.IsValidIndex(25) && Channels[25].Component)
    {
        const float Goal=bSilent?.001f:S.Phase==Beat::Finale || S.Phase==Beat::End?.032f:
            (S.Running()?.36f+.179f*S.Siren:.25f)*(S.SpeakLeft>0.f?.58f:1.f);
        auto& V=Channels[25];
        V.Level=FMath::FInterpTo(V.Level,Goal,Dt,4.2f);
        V.Component->SetVolumeMultiplier(V.Level);
    }
    if (Channels.IsValidIndex(30) && Channels[30].Component) Channels[30].Component->SetVolumeMultiplier(bSilent?.001f:.56f);
    if (S.Phase==Beat::Ring && S.Time>S.Wait)
    {
        if (S.Time>.6f) Fire(26,TEXT("ys_call"),.49f);
        S.Wait=S.Time+3.28f;
    }
    if (S.Running() && S.Gap<885.f && S.Lock<=0.f)
    {
        S.Brink-=Dt;
        if (S.Brink<=0.f)
        {
            Fire(31,TEXT("ys_tick"),.048f+.118f*S.Siren,.49f+.11f*S.Siren);
            S.Brink=.742f-.49f*S.Siren;
        }
    }
}
void FSCRiver::NightTrack(float Dt)
{
    auto& S=Chase;
    const FVector Me=Hero->Feet();
    S.Cool=FMath::Max(0.f,S.Cool-Dt);S.Lock=FMath::Max(0.f,S.Lock-Dt);S.Lead-=Dt;
    S.Card=FMath::Max(0.f,S.Card-Dt);
    const int32 Last=S.Course.Num()-1;
    S.Gap=FVector::Dist2D(S.Bot,Me);
    // Recover guidance if someone cuts a corner or takes a parallel line through the square.
    int32 Found=S.Index;
    for (int32 I=S.Index;I<Last;++I)
    {
        const FVector A=I==0?S.Start:S.Course[I-1],B=S.Course[I];
        const FVector Along=(B-A).GetSafeNormal2D();
        const float Radius=S.Stage==0?65.f:S.Stage==1?117.f:166.f;
        const float Dist=FVector::Dist2D(Me,B);
        if (Dist<Radius || (FVector::DotProduct(Me-B,Along)>0. && Dist<Radius+211.f)) Found=I+1;
        const FVector C=S.Course[I+1];
        if (FVector::Dist2D(C,Me)<FVector::Dist2D(C,B)-35. &&
            FMath::PointDistToSegment(Me,B,C)<(S.Stage==0?95.:236.)) Found=I+1;
    }
    if (Found>S.Index)
    {
        S.Index=Found;
        UE_LOG(LogTemp,Display,TEXT("SC Midnight turn %d.%d t=%.2f gap=%.1f at=%s"),S.Stage,S.Index,S.Time,S.Gap,*Me.ToString());
    }
    S.Beacon=S.Course[S.Index];
    const float Finish=FVector::Dist2D(S.Course.Last(),Me);
    S.Range=FVector::Dist2D(S.Beacon,Me);
    S.bStation=Finish<(S.Stage==0?205.f:S.Stage==1?222.f:118.f) && FMath::Abs(S.Course.Last().Z-Me.Z)<157.;
    if (S.bStation && S.Stage<2 && (Pad.Talk || Pad.Signal))
    {
        NightStage(S.Stage+1,false);return;
    }
    if (S.Stage==2)
    {
        S.Progress=FMath::Clamp(S.Progress+Dt*(S.bStation && (Pad.Signal || Pad.Talk)?.83f:-1.43f),0.f,1.f);
        if (S.Progress>=.999f)
        {
            S.Facing=(Me-S.Bot).Rotation().Yaw;
            S.Unit->LookYaw=0.f; S.Unit->PlaceFeet(S.Bot,S.Facing,false);
            S.Gap=FVector::Dist2D(Me,S.Bot);
            S.Lock=0.f;
            UE_LOG(LogTemp,Display,TEXT("SC Midnight attached stand=%.2f cm mic=%.2f cm receiver=%.2f cm"),
                Finish,FVector::Dist2D(Me,FVector(17592.,-152.6,33.6)),S.Gap);
            NightBeat(Beat::LastCall);
            Fire(25,TEXT("ys_air"),.31f,1.f,true);
            return;
        }
    }
    if (Pad.Jump && S.Cool<=0.f)
    {
        S.Lock=3.08f; S.Cool=6.43f; S.Card=1.6f;
        S.Decoy=Me; ++S.Used; S.bPulse=true;
        // Play the protagonist's voice at a point she has already passed. The
        // receiver commits to that sound for a few seconds, even after she moves.
        if (S.Trail.Num()>1) S.Decoy=S.Trail[FMath::Max(0,S.Trail.Num()-9)];
        if (FVector::Dist2D(S.Decoy,S.Bot)<190.) S.Decoy=S.Bot-(Me-S.Bot).GetSafeNormal2D()*213.;
        // Bounce the decoy off the curb when the unit is coming head on.
        // Its sidestep opens a lane without turning off pursuit or
        // walking either character through the other's silhouette.
        if (S.Stage>0 && S.Bot.X-Me.X>95. && S.Gap<770.f)
            S.Decoy.Y-=160.;
        const FVector Source=S.Decoy+FVector(0,0,128.);
        Fire(26,TEXT("ys_echo"),.69f);
        Fire(27,TEXT("ys10"),.67f,1.f,false,&Source);
        UE_LOG(LogTemp,Display,TEXT("SC Midnight echo stage=%d used=%d t=%.2f gap=%.2f"),S.Stage,S.Used,S.Time,S.Gap);
    }
    if (S.Trail.IsEmpty() || FVector::Dist2D(S.Trail.Last(),Me)>31.) S.Trail.Add(Me);
    if (S.Trail.Num()>750) S.Trail.RemoveAt(0,100,EAllowShrinking::No);
    // Character movement stays authoritative. With no look input, steer gently
    // into the next bend. Strafing, stopping and looking around remain manual.
    if (FMath::Abs(Pad.MX)+FMath::Abs(Pad.MY)>.055f) S.TurnHold=.95f;
    else S.TurnHold-=Dt;
    if (Pad.Recenter) {S.TurnHold=-.01f;Yaw=(S.Beacon-Me).Rotation().Yaw;Pitch=-9.f;}
    const bool Guide=S.TurnHold<=0.f && Pad.Forward>.04f && FMath::Abs(Pad.Right)<.13f && (!S.bStation || S.Stage==2);
    const FVector Aim=(S.Beacon-Me).GetSafeNormal2D();
    if (Guide)
    {
        const float Theta=FMath::FindDeltaAngleDegrees(Yaw,float(Aim.Rotation().Yaw));
        Yaw=FRotator::NormalizeAxis(Yaw+Theta*Blend(Dt,7.5f));
        Pitch=FMath::FInterpTo(Pitch,-10.7f,Dt,3.9f);
    }
    const bool AtMic=S.Stage==2 && S.bStation && (Pad.Signal || Pad.Talk);
    const bool Stopping=S.bStation && (Pad.Signal || (Pad.Forward>.1f && S.TurnHold<=0.f && S.Range<(S.Stage==2?37.f:96.f) && FMath::Abs(Pad.Right)<.1f));
    if (AtMic)
    {
        if (Finish>14.f) Hero->WalkInput(Aim,false,FMath::Clamp(Finish/55.f,.19f,1.f));
        else
        {
            const float Toward=(FVector(17592.,-152.6,33.6)-Me).Rotation().Yaw;
            Hero->SetActorRotation(FRotator(0.,FMath::FixedTurn(float(Hero->GetActorRotation().Yaw),Toward,Dt*215.f),0.));
        }
    }
    else if (!Stopping)
    {
        if (Guide)
        {
            FVector Go=Aim;
            // Yield around a close pedestrian, without modifying their animation.
            if(S.Stage>0 && S.Range>201.)
            {
                FVector SideAxis=FVector::CrossProduct(FVector::UpVector,Aim);
                float Nearest=224.f,Lateral=0.f;
                for(const auto& N:Folks)
                {
                    if (!N.Pawn || FMath::Abs(N.P.Z-Me.Z)>96.) continue;
                    const FVector Rel=N.P-Me;
                    const float Forward=FVector::DotProduct(Rel,Aim),SideGap=FVector::DotProduct(Rel,SideAxis);
                    if(Forward>2.f && Forward<Nearest && FMath::Abs(SideGap)<66.f){Nearest=Forward;Lateral=SideGap;}
                }
                if(Nearest<224.f) Go=(Aim+SideAxis*(Lateral>0.f?-1.:1.)*FMath::Clamp((221.f-Nearest)/139.f,.18f,.88f)).GetSafeNormal2D();
            }
            Hero->WalkInput(Go,Pad.Run,Pad.Forward);
        }
        else
        {
            FVector V=FRotator(0,Yaw,0).RotateVector(FVector(Pad.Forward,Pad.Right,0.));
            Hero->WalkInput(V.GetSafeNormal2D(),Pad.Run,FMath::Min(1.f,float(V.Size2D())));
        }
    }
    // Locate a recent reachable point on the player's traversed path. Follow the
    // path around walls until the player is visible again. No path warping during a chase.
    FCollisionQueryParams Q(SCENE_QUERY_STAT(YSWalk),false,S.Unit);
    Q.AddIgnoredActor(Hero);
    auto Visible=[&](const FVector& To)
    {
        return !W->LineTraceTestByObjectType(S.Bot+FVector(0,0,101.),To+FVector(0,0,101.),
            FCollisionObjectQueryParams(ECC_WorldStatic),Q);
    };
    FVector Goal=Me;
    if (S.Lock>0.f) Goal=S.Decoy;
    else if (!Visible(Me))
    {
        bool FoundPath=false;
        for(int32 I=S.Trail.Num()-1;I>=0;I-=3)
        {
            if (FVector::Dist2D(S.Bot,S.Trail[I])>1280.f) continue;
            if (Visible(S.Trail[I])){Goal=S.Trail[I];FoundPath=true;break;}
        }
        if(!FoundPath) Goal=S.Bot;
    }
    const float ToGoal=FVector::Dist2D(S.Bot,Goal);
    const float Assist=FMath::Min(37.f,S.Retry*11.f);
    float Speed=(S.Stage==0?337.f:S.Stage==1?522.f:552.f)-Assist;
    if (S.Gap>1580.f) Speed+=75.f;
    if (S.Lock>0.f) Speed=S.Lock>1.38f?198.f:0.f;
    else if (S.Lead>0.f) Speed=0.f;
    if (ToGoal<28.f) Speed=0.f;
    S.Speed=FMath::FInterpTo(S.Speed,Speed,Dt,8.2f);
    if (ToGoal>5.f)
    {
        auto Dir=(Goal-S.Bot).GetSafeNormal2D();
        if (S.Lock>.1f && S.Stage>0 && S.Bot.X>Me.X-30. && S.Gap<618.f)
        {
            const float LaneGap=float(S.Bot.Y-Me.Y);
            if (LaneGap<92.f && LaneGap>-110.f)
            {
                const float EaseOff=FMath::Clamp((LaneGap+110.f)/38.f,0.f,1.f);
                Dir=(Dir+FVector(0.,-1.73*EaseOff,0.)).GetSafeNormal2D();
            }
        }
        const float Difference=FMath::FindDeltaAngleDegrees(S.Facing,float(Dir.Rotation().Yaw));
        S.Facing=FRotator::NormalizeAxis(S.Facing+FMath::Clamp(Difference,-Dt*498.f,Dt*498.f));
        const float Length=FMath::Min(float(ToGoal),S.Speed*Dt)*FMath::Clamp(1.37f-FMath::Abs(Difference)/119.f,.02f,1.f);
        FVector Step=S.Bot+Dir*Length;
        FHitResult Floor;
        if (W->LineTraceSingleByObjectType(Floor,Step+FVector(0,0,39.),Step-FVector(0,0,79.),
           FCollisionObjectQueryParams(ECC_WorldStatic),Q) && Floor.ImpactNormal.Z>.68)
            Step.Z=Floor.ImpactPoint.Z;
        else Step.Z=FMath::FInterpTo(S.Bot.Z,Goal.Z,double(Dt),3.);
        if (Visible(Step)) S.Bot=Step;
        S.Stride+=Length;
        S.Unit->MovementSpeed=FMath::Min(S.Speed,Length/FMath::Max(.001f,Dt));
        if (S.Stride>147.f && Length>0.)
        {
            S.Stride-=147.f;
            const FVector Foot=S.Bot+FVector(0.,0.,18.);
            Fire(28,TEXT("ys_foot"),.39f+.47f*S.Siren,RNG.FRandRange(.91f,1.044f),false,&Foot);
        }
    }
    else S.Unit->MovementSpeed=0.f;
    S.Unit->PlaceFeet(S.Bot,S.Facing,false);
    S.Unit->LookYaw=FMath::Clamp(FMath::FindDeltaAngleDegrees(S.Facing,float((Me-S.Bot).Rotation().Yaw)),-29.f,29.f);
    S.Unit->bAttending=S.Lock<=0.f;
    S.Siren=FMath::FInterpTo(S.Siren,S.Lock>0.f?0.f:FMath::Clamp((1100.f-S.Gap)/1030.f,0.f,1.f),Dt,7.f);
    if (S.Stage==1 && S.Time>10.2f && !S.bWarned && S.SpeakLeft<=0.f)
    {
        S.bWarned=true; NightVoice(12);
    }
    if (S.Stage!=0 && S.Time>4.f && S.Gap<316.f && S.Lock<=0.f && !S.bWarnedClose && S.SpeakLeft<=0.f)
    {
        S.bWarnedClose=true;NightVoice(28);
    }
    const bool Close=FVector::Dist2D(S.Bot,Me)<106. && FMath::Abs(S.Bot.Z-Me.Z)<116. && S.Lock<=0.f && Visible(Me);
    S.Near=Close?S.Near+Dt:0.f;
    const bool Strayed=S.Stage==0?Me.Z<13000.:S.Stage==1?(Me.Z<3620. || Me.Z>4600.):(Me.Z<-200. || Me.Z>508.);
    if (S.Near>.148f || Strayed || S.Time>94.f) NightBeat(Beat::Rewind);
}
void FSCRiver::NightStep(float Dt)
{
    auto& S=Chase;
    if (!S.Unit || !IsValid(S.Unit)) {FinishMidnight();return;}
    if (Pad.Back || Pad.StoryKey)
    {
        S.Paused=!S.Paused;
        for (int32 I=24;I<Channels.Num();++I)
            if (Channels[I].Component) Channels[I].Component->SetPaused(S.Paused);
        Hero->GetCharacterMovement()->StopMovementImmediately();
        if (S.Paused) S.Unit->MovementSpeed=0.f;
        return;
    }
    if (S.Paused)
    {
        if (Pad.Choice==1 || Pad.Switch) {FinishMidnight();return;}
        if (Pad.Choice==0 || Pad.Talk || Pad.Accept)
        {
            S.Paused=false;
            for (int32 I=24;I<Channels.Num();++I) if (Channels[I].Component) Channels[I].Component->SetPaused(false);
        }
        return;
    }
    S.Time+=Dt;
    NightAudio(Dt);
    const bool Free=S.Lines.IsEmpty() && S.SpeakLeft<=0.f;
    const bool Next=(Pad.Talk || Pad.Accept || Pad.Jump) && S.Time>.228f;
    if (S.Running())
    {
        if (Pad.Reset) {++S.Retry;NightStage(S.Stage,true);return;}
        S.Seconds+=Dt; NightTrack(Dt);
    }
    else if (S.Phase==Beat::Ring)
    {
        if (Next) NightBeat(Beat::Call);
    }
    else if (S.Phase==Beat::Call)
    {
        Hero->LookYaw=S.VO==6?-39.f:S.VO==3?-9.f:4.f;
        Hero->bAttending=true;Hero->FocusPitch=S.VO==6?1.f:-8.f;
        S.Unit->LookYaw=FMath::FInterpTo(S.Unit->LookYaw,S.VO>=5?0.f:21.f,Dt,5.f);
        S.Unit->FocusPitch=FMath::FInterpTo(S.Unit->FocusPitch,S.VO>=5?1.f:-10.f,Dt,5.2f);
        if ((Free && S.After<-.1f) || Next) NightStage(0,false);
    }
    else if (S.Phase==Beat::Eleven || S.Phase==Beat::River)
    {
        Black=FMath::Clamp(1.f-S.Time*1.63f,0.f,1.f);
        if ((Free && S.After<0.f) || Next)
        {
            NightBeat(S.Stage==1?Beat::Plaza:Beat::Quay);
            Fire(26,TEXT("ys_carrier"),.47f);
        }
    }
    else if (S.Phase==Beat::LastCall)
    {
        const FVector Delta=Hero->Feet()-S.Bot;
        S.Gap=float(Delta.Size2D());
        const float Slow=FMath::Clamp((S.Gap-107.f)/FMath::Max(.1f,S.FinalCount),0.f,126.f);
        const float Rate=S.Ready?Slow:FMath::Clamp((S.Gap-538.f)*2.f,0.f,430.f);
        S.Bot+=Delta.GetSafeNormal2D()*(Rate*Dt);
        S.Unit->MovementSpeed=Rate;
        S.Unit->PlaceFeet(S.Bot,S.Facing,false);
        if (S.VO==18 || S.Ready || (Next && S.Time>.84f))
        {
            if (!S.Ready && S.VO!=18)
            {
                S.Lines.Reset();NightVoice(18);
            }
            const bool Accept=S.Ready && S.FinalCount<9.8f;
            S.Ready=true;
            S.FinalCount-=Dt;
            const int32 Tick=FMath::CeilToInt(S.FinalCount);
            if (S.LastSecond!=Tick)
            {
                S.LastSecond=Tick;
                if (Tick<8) Fire(31,TEXT("ys_tick"),.316f,1.06f-Tick*.026f);
            }
            if (Accept && (Pad.Choice==0 || Pad.Choice==1 || Pad.Talk || Pad.Switch))
            {
                S.Ending=Pad.Choice==1 || Pad.Switch?1:0;
                NightBeat(Beat::Finale);
            }
            else if (S.FinalCount<=0.f) NightBeat(Beat::Rewind);
        }
    }
    else if (S.Phase==Beat::Finale)
    {
        S.Unit->FocusPitch=FMath::FInterpTo(S.Unit->FocusPitch,S.Ending==1 && S.VO==29?5.f:S.bShout?-17.f:0.f,Dt,3.5f);
        if (!S.bShout && ((S.Ending==0 && S.VO==20) || (S.Ending==1 && S.VO==24)))
        {
            S.bShout=true; Fire(26,S.Ending==0?TEXT("ys_echo"):TEXT("ys_stop"),.58f);
        }
        if ((Free && S.After<-.4f) || (Next && S.Time>1.6f)) NightBeat(Beat::End);
    }
    else if (S.Phase==Beat::Rewind)
    {
        if (Next || Pad.Reset) NightStage(S.Stage,true);
    }
    else if (S.Phase==Beat::End)
    {
        if (Pad.Reset && S.Time>.28f)
        {
            S.Ending=-1;S.bWon=false;S.bReplayed=true;S.Seconds=0.f;S.Retry=0;S.Used=0;
            Fire(30,TEXT("ys_carrier"),.52f);
            NightStage(0,false);
        }
        else if (Next) {FinishMidnight();return;}
    }
    if (S.Eye)
    {
        const bool WarmUp=S.Phase==Beat::Ring || (S.Phase==Beat::Call && S.VO<5);
        const bool Dormant=S.Phase==Beat::End || (S.Phase==Beat::Finale && S.bShout && S.VO!=29);
        const FVector V=FRotator(0,S.Facing,0).Vector();
        S.Eye->SetWorldLocation(S.Bot+FVector(0,0,156.)+V*24.);
        S.Eye->SetIntensity(Dormant?0.f:WarmUp?.06f:S.Lock>0.f?.42f:1.52f+.111f*FMath::Sin(Age*3.28f));
    }
}
void FSCRiver::NightView(float Dt)
{
    auto& S=Chase;
    if (S.Paused) return;
    const FVector Me=Hero->Feet(),Enemy=S.Bot;
    auto Shot=[&](int32 ShotID,FVector Cam,FVector At,float FOV,float Iris=4.7f)
    {
        View V;
        V.P=Cam;V.R=(At-Cam).Rotation();V.Focus=FVector::Dist(Cam,At);V.Fov=FOV;V.Aperture=Iris;
        V.bCut=bCut || S.Shot!=ShotID;S.Shot=ShotID;bCut=false;
        SetEye(V);
    };
    const float T=S.Time;
    // A live second unit for promo takes only. It observes the ordinary
    // controller run and cannot change actors, time, collision or AI.
    static const bool SideTake=FParse::Param(FCommandLine::Get(),TEXT("SCSecondUnit"));
    if (bAuto && SideTake)
    {
        const FVector Axis=FRotator(0,S.Facing,0).Vector(),Across=FVector::CrossProduct(FVector::UpVector,Axis);
        if (S.Phase==Beat::Call && (S.VO==5 || S.VO==6))
        {
            if (S.VO==5)
            {
                const float K=FMath::Clamp((T-12.3f)*.206f,0.f,1.f);
                const FVector Detail=Enemy+FVector(0.,0.,51.+64.*K)+Across*23.;
                Shot(41,Detail+Axis*89.+Across*(79.-61.*K)-FVector(0,0,7.),Detail,33.4f,4.1f);
            }
            else
            {
                const FVector Eyes=S.Unit->Cornea();
                const float K=FMath::Clamp((T-16.7f)*.26f,0.f,1.f);
                Shot(42,Eyes+Axis*(107.-34.*K)+Across*(-42.+56.*K)+FVector(0.,0.,-7.),Eyes,34.f-6.f*K,5.8f);
            }
            return;
        }
        if (S.Phase==Beat::Plaza)
        {
            if (T<4.5f) Shot(43,FVector(4228.,8240.,4200.),FMath::Lerp(Me,Enemy,.43)+FVector(0,0,99.),63.f,7.9f);
            else if (T<8.3f) Shot(44,Me+FVector(-257.,-512.,436.),Me+FVector(318.,0.,97.),68.f,8.f);
            else if (T<12.3f) Shot(45,Enemy+FVector(262.,-186.,48.),Enemy+FVector(0,0,87.),63.f,6.3f);
            else if (T<16.4f) Shot(46,Me+FVector(386.,-194.,112.),Me+FVector(-90.,0.,104.),51.f,6.f);
            else Shot(47,FVector(9415.,5212.,4764.),Me+FVector(0,0,82.),65.f,8.5f);
            return;
        }
        if (S.Phase==Beat::Quay)
        {
            if (T<3.4f) Shot(48,Me+FVector(77.,-265.,86.),FMath::Lerp(Me,Enemy,.18)+FVector(0,0,95.),68.f,7.7f);
            else if (T<6.6f) Shot(49,Enemy+FVector(218.,-122.,29.),Enemy+FVector(0,0,67.),56.f,7.f);
            else if (T<11.2f) Shot(50,Me+FVector(267.,-95.,126.),Me+FVector(-87.,0,141.),46.f,8.3f);
            else if (T<13.5f) Shot(51,Me+FVector(-208.,-250.,143.),Me+FVector(250.,0,113.),68.f,7.f);
            else Shot(52,Enemy+FVector(257.,-127.,87.),Enemy+FVector(0.,0.,135.),50.f,6.6f);
            return;
        }
        if (S.Phase==Beat::LastCall && S.Ready)
        {
            const FVector Eyes=S.Unit->Cornea();
            Shot(53,Eyes+Axis*147.-Across*(54.-(10.-S.FinalCount)*9.)+FVector(0.,0.,-22.),Eyes-FVector(0.,0.,10.),39.f,5.6f);
            return;
        }
    }
    if (S.Running())
    {
        const bool Behind=Pad.Rear;
        if (Behind!=S.bRear){S.bRear=Behind;bCut=true;}
        if (Behind)
        {
            const FVector Toward=FRotator(0,Yaw,0).Vector();
            const FVector A=Me+FVector(0.,0.,151.),SideAxis=FVector::CrossProduct(FVector::UpVector,Toward);
            FVector Location=A+245.*Toward+66.*SideAxis+FVector(0,0,22.);
            FHitResult Obstacle;
            FCollisionQueryParams Q(SCENE_QUERY_STAT(YSRear),false,Hero);
            Q.AddIgnoredActor(S.Unit);
            if(W->SweepSingleByChannel(Obstacle,A,Location,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(12.),Q))
                Location=FMath::Lerp(A,Location,FMath::Clamp(Obstacle.Time-.054f,.14f,1.f));
            Shot(31,Location,A-Toward*252.-SideAxis*38.-FVector(0,0,45.),78.1f,8.f);
            return;
        }
        FrameStep(Dt);
        View V=Frame;
        V.Fov+=FMath::Clamp(Hero->MovementSpeed/497.f,0.f,1.f)*5.1f;
        V.Aperture=7.f;
        SetEye(V);
        S.Shot=-1;
        return;
    }
    if (S.Phase==Beat::Ring)
    {
        const float U=1.f-FMath::Exp(-T*.16f);
        Shot(0,Me+FVector(-253.+49.*U,-129.+33.*U,161.+7.*U),Me+FVector(24.,-23.,135.),47.f-5.f*U);
    }
    else if (S.Phase==Beat::Call)
    {
        const float U=FMath::Clamp(T/20.f,0.f,1.f);
        if (S.VO==5 || S.VO==6)
        {
            const float N=FMath::Clamp((T-11.f)/9.f,0.f,1.f);
            const FVector Axis=FRotator(0,S.Facing,0).Vector(),Right=FVector::CrossProduct(FVector::UpVector,Axis);
            const FVector Centre=S.Unit->Cornea()-Axis*4.;
            Shot(4,Centre+Axis*(221.-91.*N)+Right*(70.-54.*N)+FVector(0,0,-23.+23.*N),
                Centre-FVector(0,0,11.-9.*N),43.f-8.f*N,5.4f);
        }
        else if (S.VO==2)
        {
            Shot(2,FVector(10273.,-25400.-T*305.,2142.+T*120.),FVector(8110.,2220.,3675.),48.f,8.1f);
        }
        else
        {
            const FVector A=Hero->Cornea();
            Shot(1,A+FVector(-155.+46.*U,-86.+88.*U,10.-13.*U),A+FVector(0,-3,-8.),36.5f-3.f*U,3.4f);
        }
    }
    else if (S.Phase==Beat::Eleven || S.Phase==Beat::River)
    {
        const FVector Aim=Enemy+FVector(0.,0.,144.);
        const FVector Axis=(Me-Enemy).GetSafeNormal2D();
        const float U=FMath::Clamp(T/7.9f,0.f,1.f);
        if (T<1.74f)
        {
            Shot(6,Me+Axis*153.+FVector(0,66,154.),Aim-FVector(0.,0.,41.),53.f-4.6f*T,6.8f);
        }
        else
        {
            const FVector Centre=S.Unit->Cornea()-Axis*4.;
            const float Bend=S.Stage==1?1.f:-1.f;
            Shot(7,Centre+Axis*(238.-109.*U)+FVector(0,Bend*(57.-83.*U),-12.-2.*U),
                Centre-FVector(0,0,12.-8.*U),40.4f-4.5f*U,5.6f);
        }
    }
    else if (S.Phase==Beat::LastCall)
    {
        if (!S.Ready && (S.VO<0 || S.VO==16))
        {
            const FVector Mic(17592.,-152.6,33.6);
            Shot(13,Me+FVector(-66.+5.*T,-149.,157.+2.*T),FMath::Lerp(Me,Mic,.57)+FVector(0,0,136.),50.f-T,5.2f);
        }
        else
        {
            const float Push=FMath::Clamp((T-2.f)/11.f,0.f,1.f);
            Shot(8,Me+FVector(183.-Push*30.,-117.,154.),Me+FVector(-131.,-17.,133.),57.8f-3.2f*Push,9.2f);
        }
    }
    else if (S.Phase==Beat::Rewind)
    {
        const FVector A=FRotator(0,S.Facing,0).Vector();
        const FVector Y=FVector::CrossProduct(FVector::UpVector,A);
        const FVector Look=S.Unit->Cornea()-A*3.;
        Shot(9,Look+A*68.-Y*(73.+FMath::Min(2.f,T)*6.)+FVector(0,0,-7.),Look+A*2.,48.f);
    }
    else if (S.Phase==Beat::Finale && S.VO==20)
    {
        const float U=FMath::Clamp((T-2.7f)/3.6f,0.f,1.f);
        Shot(14,FVector(11896.+58.*U,-46.+26.*U,215.-8.*U),
            FVector(12028.,189.,186.+5.*U),43.5f-4.1f*U,4.7f);
    }
    else if (S.Phase==Beat::Finale && (S.VO==29 || S.VO==23 || S.VO==19 || S.VO<0))
    {
        if(S.VO==29)
        {
            const FVector Look=S.Unit->Cornea();
            Shot(11,Look+FVector(138,-51,-7.),Look-FVector(0,0,4.),35.4f,5.6f);
        }
        else
        {
            const FVector Eye=Hero->Cornea();
            Shot(10,Eye+FVector(161.-T*7.,-56.,5.),Eye-FVector(0,0,7.),36.f,4.7f);
        }
    }
    else
    {
        const float U=FMath::Clamp((T+(S.Phase==Beat::End?13.f:0.f))*.048f,0.f,1.f);
        Shot(12,FVector(12000.+1938.*U,-21650.-10041.*U,1491.+1507.*U),FVector(10144.,2311.,1100.),58.8f,6.9f);
    }
}
