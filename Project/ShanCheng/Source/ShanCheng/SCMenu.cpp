#include "SCRiver.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Engine/World.h"

using namespace SCX;
void FSCRiver::Overlay(float Dt)
{
    if (Crossing || LiftTime>=0.f || PhotoTime>=0.f) return;
    if (TrialTime>=0.f)
    {
        if (Pad.Back || (TrialTime>.51f && (Pad.Accept || Pad.Talk))) EndTrial();
        return;
    }
    const auto Choose=[&](int32 Count)
    {
        if (Count<=0) return -1;
        if (Pad.Following) Selection=(Selection+1)%Count;
        if (Pad.Preceding) Selection=(Selection+Count-1)%Count;
        if (Pad.Choice>=0 && Pad.Choice<Count) return Pad.Choice;
        if (Pad.Accept || Pad.Talk) return Selection;
        return -1;
    };
    switch (Panel)
    {
    case Screen::Talk:
    {
        if (Pad.Back) {FinishTalk();break;}
        if (PoseTimer<.18f) break;
        if (ChatMode<=1)
        {
            const int32 I=Choose(ChatMode==1?2:3);
            if (I>=0) Answer(ChatMode==1 && I==1?2:I);
        }
        else if (Pad.Talk || Pad.Accept || Pad.Choice==0) FinishTalk();
        break;
    }
    case Screen::Lift:
    {
        if (Pad.Back) {Panel=Screen::World;break;}
        const int32 I=Choose(3);
        if (I>=0) Travel(I);
        break;
    }
    case Screen::Journal:
    {
        if (Pad.Back || Pad.Map) {Panel=Screen::World;break;}
        if (Pad.Next || PC->WasInputKeyJustPressed(EKeys::Right)) {TabPage=(TabPage+1)%4;Selection=0;}
        if (PC->WasInputKeyJustPressed(EKeys::Left)) {TabPage=(TabPage+3)%4;Selection=0;}
        const int32 U=Choose(TabPage==0?Done.Num():TabPage==1?Items(Play,TEXT("stamps")).Num():TabPage==2?Best.Num():0);
        if (U<0) break;
        if (TabPage==0)
        {
            if (Stage(U)) {Focus=U; Marker=-1;Hint(Str(Job(U),TEXT("title")),Str(Stage(U),TEXT("title")));}
            else
            {
                Marker=U; Hint(Str(Folks[U].Info,TEXT("name")),Str(Folks[U].Info,TEXT("spot")));
            }
            Challenge=-1;
        }
        if (TabPage==1)
        {
            Marker=-2-U;Challenge=-1;
            Hint(Str(ChildAt(Play,TEXT("stamps"),U),TEXT("label")),Collected.Contains(U)?TEXT("已盖章"):TEXT("前往盖章"));
        }
        if (TabPage==2)
        {
            Challenge=U;Watch=-1.f;Gate=0;
            Hint(Str(Event(U),TEXT("title")),Car?TEXT("开过起点开始计时"):TEXT("先上车，经过起点才计时"));
        }
        WriteState();Panel=Screen::World; break;
    }
    case Screen::Photo:
        if (Pad.Back || Pad.Photo) {Panel=Screen::World;bCut=true;}
        else if (Pad.Accept || Pad.Talk) TakePhoto(-1);
        if (Pad.Recenter) {Snapshot=Frame;Snapshot.Fov=61.f;}
        break;
    case Screen::Leave:
    {
        const int32 I=Choose(3);
        if (Pad.Back || I==0) {Panel=Screen::World;break;}
        if (I==2) {OpenSettings();break;}
        if (I==1)
        {
            WriteState();bExitAsked=true;
            UKismetSystemLibrary::QuitGame(W,PC,EQuitPreference::Quit,false);
        }
        break;
    }
    case Screen::World:
    {
        if (Pad.Back) {Selection=0; Panel=Screen::Leave;break;}
        if (Pad.Map) {Panel=Screen::Journal;TabPage=0;Selection=FMath::Max(0,Current());break;}
        if (Pad.Photo && (!bRobot || (!Hero->bFallingNow && JetTimer<=0.f)) && (!Car || FMath::Abs(Car->SpeedKmh())<4.f))
        {
            Hero->GetCharacterMovement()->StopMovementImmediately();
            Snapshot=Frame;Panel=Screen::Photo;break;
        }
        if (Pad.Reset)
        {
            if (bRobot && (JetTimer>0.f || bJetFall)) {JetTimer=0.f;JetPulse=0.f;bJetFall=false;JetRest=4.f;
                Hero->Jets=0.f;StopSound(22);
                auto* Motion=Hero->GetCharacterMovement();
                Motion->GravityScale=1.19f;Motion->AirControl=.38f;Motion->FallingLateralFriction=0.f;Motion->BrakingDecelerationFalling=0.f;}
            Rescue();break;
        }
        if (Pad.Home)
        {
            if (bRobot) Hint(TEXT("B    断开遥控后再回家"));
            else if (AtHome()) Hint(TEXT("已经到家了"),TEXT("从门旁乘电梯回沧白路"));
            else if (!Car && !Hero->bFallingNow && LeanIn<0.f && !bGettingParcel) Travel(6);
            else Hint(TEXT("请先下车或着地"));
            break;
        }
        if (Pad.Robot)
        {
            if (!HasRobot()) Hint(TEXT("Vanso 机器人 V01"),TEXT("去 Vanso 前台找许岸，完成委托《第一视角》"));
            else if (LeanIn<0.f && !bGettingParcel) Form(!bRobot,true);
            break;
        }
        if (Pad.Switch && !Hero->bFallingNow && JetTimer<=0.f)
        {
            if (Car) Alight(); else Mount();
            break;
        }
        if (!Car && Pad.Talk && !Hero->bFallingNow) {Activate();break;}
        if (Pad.Next)
        {
            Marker=-1;
            if (Challenge>=0) {Challenge=-1;Hint(TEXT("已退出计时"),TEXT("可重新发车"));break;}
            int32 Id=Current();
            for (int32 J=1;J<=Done.Num();++J)
            {
                int32 I=(Id+J)%Done.Num();
                if (Stage(I)) {Focus=I;Hint(Str(Job(I),TEXT("title")),Str(Stage(I),TEXT("title")));break;}
            }
            if (Current()<0) Hint(TEXT("街区手记"),TEXT("TAB   寻找街坊、印章和驾驶线路"));
        }
        if (Pad.Event)
        {
            if (Challenge<0) {Challenge=0;Watch=-1.f;Gate=0;Hint(TEXT("嘉滨折返"),TEXT("驶过起点开始计时   G 退出"));}
            else {Challenge=-1;Hint(TEXT("已退出计时"));}
        }
        if (Pad.Clock)
        {
            Hour=(Hour+1)%4;
            const TCHAR* T[]={TEXT("华灯初上"),TEXT("雾里清晨"),TEXT("江畔午后"),TEXT("落日余晖")};
            Hint(T[Hour],TEXT("T   切换时段"),2.f);
            WriteState();
        }
        if (Pad.Storm)
        {
            Climate=(Climate+1)%3;
            const TCHAR* WeatherType[]={TEXT("雨后"),TEXT("细雨"),TEXT("晴间多云")};
            Hint(WeatherType[Climate],TEXT("Y   切换天气"),2.f);
            WriteState();
        }
        break;
    }
    }
}
void FSCRiver::Travel(int32 To)
{
    const Obj Stop=ChildAt(Play,TEXT("lifts"),To);
    Panel=Screen::World; if (!Stop) return;
    if (FVector::Dist(Pos(Stop),PlayerFeet())<500.)
    {Hint(TEXT("已经在这一层"));return;}
    Destination=To; LiftTime=0.f; bSnap=false;
    Hero->GetCharacterMovement()->StopMovementImmediately();
    Fire(1,TEXT("lift"),.65f);
}
void FSCRiver::Portal(float Dt)
{
    if (LiftTime<0.f) return;
    LiftTime+=Dt;
    Black=FMath::Min(Ease(LiftTime/.38f),1.f-Ease((LiftTime-1.08f)/.53f));
    if (!bSnap && LiftTime>=.48f)
    {
        bSnap=true;
        const Obj Stop=ChildAt(Play,TEXT("lifts"),Destination);
        Yaw=Number(Stop,TEXT("yaw"));Pitch=-9.f;
        Hero->PlaceFeet(Pos(Stop),Yaw);
        bCut=true;
        UE_LOG(LogTemp,Display,TEXT("SC Lift %d -> %s"),Destination,*Hero->Feet().ToString());
    }
    if (LiftTime>1.61f)
    {
        Fire(1,TEXT("elevator"),.65f);
        Black=0.f;LiftTime=-1.f;bSnap=false;
        const Obj Stop=ChildAt(Play,TEXT("lifts"),Destination);
        Hint(FString::Printf(TEXT("%d 楼    %s"),(int32)Number(Stop,TEXT("id")),*Str(Stop,TEXT("title"))),FString(),2.25f);
        Destination=-1;
    }
}

