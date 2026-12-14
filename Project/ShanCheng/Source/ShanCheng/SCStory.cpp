#include "SCRiver.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "UnrealClient.h"

using namespace SCX;
Obj FSCRiver::Job(int32 Id) const {return ChildAt(Play,TEXT("jobs"),Id);}
Obj FSCRiver::Stage(int32 Id) const
{
    return Done.IsValidIndex(Id) ? ChildAt(Job(Id),TEXT("stages"),Done[Id]) : nullptr;
}
Obj FSCRiver::Event(int32 Id) const
{
    return Id==0 ? Child(Play,TEXT("circuit")) : ChildAt(Play,TEXT("drives"),Id-1);
}
int32 FSCRiver::Current() const
{
    if (Stage(Focus)) return Focus;
    for (int32 I=0;I<Done.Num();++I) if (Stage(I)) return I;
    return -1;
}
Target FSCRiver::DestinationHint() const
{
    Target T;
    if (Challenge>=0)
    {
        const List& Course=Items(Event(Challenge),TEXT("points"));
        if (Course.IsValidIndex(Gate))
        {
            T.Type=Option::Use; T.P=Triple(Course[Gate]->AsArray());
            T.Text=Gate==0?TEXT("驶过起点开始计时"):TEXT("下一个路标");
        }
        return T;
    }
    const int32 Id=Current();
    Obj S=Stage(Id);
    if (S && Marker==-1)
    {
        T.P=Pos(S);
        T.Text=Str(S,TEXT("title")); T.Type=Option::Use;
        if (Str(S,TEXT("kind"))==TEXT("drive") && !Car)
        {
            float Closest=MAX_flt;
            for (auto* V:Cars)
            {
                const float D=FVector::DistSquared(PlayerFeet(),V->GetActorLocation());
                if (D<Closest && V->GetActorLocation().Z<1000.)
                {
                    Closest=D; T.P=V->GetActorLocation(); T.Text=TEXT("上车试跑"); T.Type=Option::Use;
                }
            }
        }
    }
    else if (Marker>=0 && Folks.IsValidIndex(Marker))
    {
        T.P=Folks[Marker].P; T.Text=Str(Folks[Marker].Info,TEXT("name")); T.Type=Option::Person;
    }
    else if (Marker<=-2)
    {
        const Obj Stamp=ChildAt(Play,TEXT("stamps"),-2-Marker);
        if (Stamp) {T.P=Pos(Stamp);T.Text=Str(Stamp,TEXT("label"));T.Type=Option::Stamp;}
    }
    if (T.Type!=Option::None && !Car && FMath::Abs(PlayerFeet().Z-T.P.Z)>840. && PlayerFeet().X>-5600.)
    {
        const int32 Level=Floor(PlayerFeet().Z),Goal=Floor(T.P.Z);
        const int32 Link=AtHome()?6:Level==28?4:Goal==28 && Level==11?3:Level==1?0:Level==4?1:2;
        const auto Stop=ChildAt(Play,TEXT("lifts"),Link);
        if (Stop)
        {
            const FVector Lobby=Pos(Stop);
            if (FVector::Dist2D(Lobby,PlayerFeet())<=26000.)
            {
                T.Type=Option::Lift;
                T.Text=Link==6?TEXT("从家中下楼 · 沧白路"):Link==3?TEXT("上楼 · Vanso 全球总部"):Link==4?TEXT("下楼 · 沧白路"):
                    FString::Printf(TEXT("电梯去 %d 楼"),Goal==28?11:Goal);
                T.P=Lobby;
            }
        }
    }
    return T;
}
void FSCRiver::FindNear()
{
    Nearby=Target();NextCar=-1;
    if (Car || Crossing || LiftTime>=0.f || PhotoTime>=0.f) return;
    const FVector P=PlayerFeet();
    float BestScore=-1.e6f;
    auto Put=[&](Option Type,int32 Index,const FVector& At,const FString& Label,float Radius,float Score)
    {
        const float D=FVector::Dist(P,At);
        if (D>Radius || FMath::Abs(P.Z-At.Z)>165.) return;
        const FVector Ray=(At-P).GetSafeNormal2D();
        Score+=50.f*FVector::DotProduct(Ray,FRotator(0,Yaw,0).Vector())-D*.24f;
        if (Score<=BestScore) return;
        if (D>148. && Type!=Option::Lift)
        {
            FCollisionQueryParams Ignore(SCENE_QUERY_STAT(SCRiverSpeak),false,Hero);
            if (W->LineTraceTestByChannel(P+FVector(0,0,123),At+FVector(0,0,117),ECC_Visibility,Ignore)) return;
        }
        BestScore=Score; Nearby.Type=Type;Nearby.Id=Index;Nearby.P=At;Nearby.Text=Label; Nearby.Range=D;
    };
    float Nearest=MAX_flt;
    for (int32 I=0;I<Cars.Num();++I)
    {
        auto* Vehicle=Cars[I];
        float Dist=FMath::Min(FVector::Dist(P,Vehicle->Door()),FVector::Dist(P,Vehicle->Door(-1)));
        if (Dist<Nearest && Dist<347. && FMath::Abs(Vehicle->SpeedKmh())<3.f) {Nearest=Dist;NextCar=I;}
    }
    for (int32 I=0;I<Folks.Num();++I)
    {
        auto& N=Folks[I];
        if (N.bStory)
        {
            FString Title=TEXT("和")+Str(N.Info,TEXT("name"))+TEXT("说话");
            float Priority=200.f;
            for (int32 J=0;J<Done.Num();++J)
            {
                Obj S=Stage(J);
                if ((int32)Number(S,TEXT("who"),-1)==I)
                {Title=Str(S,TEXT("title"));Priority=360.f;break;}
            }
            Put(Option::Person,I,N.P,Title,327.f,Priority);
        }
        else if (N.Pawn)
        {
            const bool Artist=N.Pawn->StreetRole>=3 && N.Pawn->StreetRole<=4;
            const bool Shop=N.Pawn->StreetRole==1 || N.Pawn->StreetRole>=6;
            const FString Name=Str(N.Info,TEXT("name"));
            Put(Option::Chat,I,N.P,Name.IsEmpty()?TEXT("打声招呼"):TEXT("和")+Name+TEXT("摆两句"),
                Artist?295.f:Shop?263.f:207.f,Artist?127.f:Shop?103.f:60.f);
        }
    }
    int32 J=0;
    for (const auto& Lift:Items(Play,TEXT("lifts")))
    {
        Put(Option::Lift,J,Pos(Lift->AsObject()),J==5?TEXT("回家 · 回声电台"):J==6?TEXT("出门 · 沧白路"):J==3?TEXT("上楼 · Vanso 全球总部"):J==4?TEXT("下楼 · 沧白路"):TEXT("乘观景电梯"),J<3?335.f:298.f,280.f);
        ++J;
    }
    J=0;
    for (const auto& V:Items(Play,TEXT("stamps")))
    {
        Obj S=V->AsObject();
        if (!Collected.Contains(J)) Put(Option::Stamp,J,Pos(S),TEXT("盖章 · ")+Str(S,TEXT("label")),244.f,158.f);
        ++J;
    }
    for (int32 I=0;I<Done.Num();++I)
    {
        Obj S=Stage(I);
        const FString Kind=Str(S,TEXT("kind"));
        if (Kind==TEXT("use") || Kind==TEXT("photo") || Kind==TEXT("pitch") || Kind==TEXT("fitcam") || Kind==TEXT("checkcam"))
            Put(Option::Use,I,Pos(S),Str(S,TEXT("title")),100.f*Number(S,TEXT("radius"),2.5),505.f);
    }
}
void FSCRiver::Speak(int32 Id,const Obj& Line,int32 Mode)
{
    if (!Folks.IsValidIndex(Id) || !Line) return;
    auto& N=Folks[Id];
    Talker=Id; ChatMode=Mode;Selection=0;
    Panel=Screen::Talk;
    Hero->GetCharacterMovement()->StopMovementImmediately();
    N.Speed=0.f; N.Pause=1.15f; N.Greeting=Mode==0?.73f:0.f;
    if (N.Pawn) N.Pawn->TalkAge=0.f;
    if (Shouter>=0)
    {
        if (Shouter!=Id && Folks.IsValidIndex(Shouter) && Folks[Shouter].Pawn)
        {
            Folks[Shouter].Pawn->TalkAge=-1.f;Folks[Shouter].Pawn->Mouth=0.f;
        }
        StopSound(18);Shouter=-1;
    }
    Who=Str(N.Info,TEXT("name"),TEXT("街坊"));
    Caption=Str(Line,TEXT("text"));
    const FString Clip=Str(Line,TEXT("clip"));
    float AudioLength=Fire(0,Clip,1.0f);
    LineLeft=FMath::Max(AudioLength+.35f,Caption.Len()*.147f+.78f);
    PoseTimer=0.f;
    UE_LOG(LogTemp,Display,TEXT("SC Conversation %d role=%s mode=%d clip=%s duration=%.2f"),Id,*Who,Mode,*Clip,AudioLength);
}
void FSCRiver::Answer(int32 Choice)
{
    if (ChatMode==-2 && Talker==CookIndex)
    {
        const Obj S=Stage(7);
        if (!S || Choice<0 || Choice>1) {FinishTalk();return;}
        if (Choice!=(int32)Number(S,TEXT("good")))
        {
            Speak(CookIndex,Child(S,TEXT("wrong")),-2);
            return;
        }
        Advance(7);
        if (Done[7]==2) Speak(CookIndex,Child(Stage(7),TEXT("reply")),-2);
        else Speak(CookIndex,Child(S,TEXT("agreed")),4);
        return;
    }
    if (!Done.IsValidIndex(Talker) || ChatMode>1 || ChatMode<0) {FinishTalk();return;}
    const Obj Q=Job(Talker);
    if (Choice==0 && Done[Talker]<0)
    {
        Done[Talker]=0;Focus=Talker;Marker=-1;
        Speak(Talker,Child(Q,TEXT("accepted")),2);
        Hint(TEXT("接下委托 · ")+Str(Q,TEXT("title")),Str(Stage(Talker),TEXT("title")),4.3f);
        WriteState();
    }
    else if (Choice==1 && ChatMode==0) Speak(Talker,Child(Q,TEXT("aside")),1);
    else FinishTalk();
}
void FSCRiver::FinishTalk()
{
    if (Folks.IsValidIndex(Talker))
    {
        auto& N=Folks[Talker];
        N.Pause=.45f;
        if (N.Pawn) N.Pawn->TalkAge=-1.f;
    }
    StopSound(0);
    ChatMode=Talker=-1; Panel=Screen::World; LineLeft=0.f;
    Selection=0;PoseTimer=0.f;RecenterTime=.48f;
    Hero->LookYaw=0.f;
    Hero->bAttending=false;
    Hero->FocusYaw=0.f;Hero->FocusPitch=0.f;
    if (bTrialRequested) BeginTrial();
    if (bGrantV01) {bGrantV01=false;ActivateStation(Obj());}
}
void FSCRiver::Advance(int32 Id)
{
    const Obj S=Stage(Id);
    if (!S) return;
    const FString Prop=Str(S,TEXT("prop"));
    if (Id==0 && Done[Id]==0)
    {
        LeanIn=0.f;
        ParcelHome=Pos(S)+FVector(0.,0.,67.3);
        Hero->GetCharacterMovement()->StopMovementImmediately();
    }
    else if ((Id==0 && (Done[Id]==1 || Done[Id]==2)) || (Id==1 && Done[Id]==0))
    {
        Receiver=Talker;
        FirstItem=Id==1?3:Done[Id]==1?1:2;
        ApproachTimeLeft=1.31f;
        Transfer=0.f;
    }
    if (Id==5)
    {
        if (Done[5]==0)
        {
            if (auto* Deck=Sets.FindRef(TEXT("Move_recorder"))) Deck->SetVisibility(false);
            Fire(1,TEXT("latch"),.441f);
        }
        if (Done[5]==1) Fire(21,TEXT("vanso_pot"),.64f);
        if (Done[5]==2) Fire(21,TEXT("vanso_jiang"),.66f);
        if (Done[5]==3) {SoundTour=0.f; RepeatTour=51.f; Fire(21,TEXT("vanso_mix"),.58f);}
        HandTime=.82f;
    }
    if (!Prop.IsEmpty())
    {
        const FName Tag(*(TEXT("Move_")+Prop));
        if (Prop!=TEXT("pepper") && Prop!=TEXT("camCase")) if (auto* Mesh=Sets.FindRef(Tag)) Mesh->SetVisibility(false);
        HandTime=Prop==TEXT("pepper")?0.f:.82f; Fire(1,TEXT("parcel"),.57f);
    }
    ++Done[Id];Focus=Id;Marker=-1;
    Obj Next=Stage(Id);
    if (!Next)
    {
        Hint(TEXT("办好了 · ")+Str(Job(Id),TEXT("title")),TEXT("纪念物   ")+Str(Job(Id),TEXT("reward")),5.f);
        Fire(1,TEXT("completed"),.69f);Focus=Current();
        if (Id==6) RefreshExhibit();
        if (Id==7)
        {
            bGrantV01=true;
            if (auto* Display=Sets.FindRef(TEXT("Move_robot"))) Display->SetVisibility(false);
            Hint(TEXT("已解锁   V01 远程驾驶权限"),TEXT("回到家中，按 B 连入 V01"),7.3f);
        }
    }
    else if (Str(S,TEXT("kind"))!=TEXT("drive") || Str(Next,TEXT("kind"))!=TEXT("drive"))
        Hint(Str(S,TEXT("reaction"),Str(Job(Id),TEXT("title"))),Str(Next,TEXT("title")),3.3f);
    UE_LOG(LogTemp,Display,TEXT("SC Progress job=%d stage=%d finished=%d"),Id,Done[Id],!Next);
    WriteState();
}
void FSCRiver::Activate()
{
    const int32 Id=Nearby.Id;
    switch (Nearby.Type)
    {
    case Option::Person:
    {
        if (!Done.IsValidIndex(Id)) return;
        const bool Known=Met.Contains(Id); Met.Add(Id);
        for (int32 J=0;J<Done.Num();++J)
        {
            const int32 I=J==0 && Current()>=0 ? Current() : J==Current()?0:J;
            Obj S=Stage(I);
            if ((int32)Number(S,TEXT("who"),-1.)==Id)
            {
                Speak(Id,Child(S,TEXT("reply")),3);
                Advance(I);return;
            }
        }
        const Obj Q=Job(Id);
        if (Done[Id]<0) Speak(Id,Child(Q,TEXT("offer")),0);
        else if (Stage(Id)) {Focus=Id;Speak(Id,Child(Q,TEXT("reminder")),3);}
        else Speak(Id,Child(Q,Known && RNG.FRand()<.54f?TEXT("idle"):TEXT("thanks")),3);
        WriteState(); break;
    }
    case Option::Chat:
        if (Folks.IsValidIndex(Id))
        {
            auto& Speaker=Folks[Id];
            int32 Index=Speaker.Chat;
            if (Index==12 || Index==13)
            {
                if ((Speaker.ChatCount++%2)==1) Index+=7;
                Speaker.CallAfter=Age+58.f;
            }
            if (Index==2 && Rain<.32f) Index=4;
            if (Index==6 && Wet<.31f) Index=0;
            if (Index==9 && Night>.81f) Index=4;
            Speak(Id,ChildAt(Play,TEXT("chats"),Index),4);
            Hero->Wave=.89f;
        }
        break;
    case Option::Lift:
        if (Id==5 || Id==6) {Travel(11-Id);break;}
        if (Id==3 || Id==4) {Travel(7-Id);break;}
        Panel=Screen::Lift;Selection=(Id+1)%3;
        if (Obj S=Stage(Current()))
            for (int32 I=0;I<3;++I) if (FMath::Min(11,Floor(Pos(S).Z))==(int32)Number(ChildAt(Play,TEXT("lifts"),I),TEXT("id"))) Selection=I;
        if (Marker>=0 && Folks.IsValidIndex(Marker)) Selection=Floor(Folks[Marker].P.Z)>=11?2:Floor(Folks[Marker].P.Z)==4?1:0;
        Hero->GetCharacterMovement()->StopMovementImmediately();
        Fire(1,TEXT("elevator"),.57f);break;
    case Option::Use:
        if (StartShopDialog(Id)) break;
        if (Str(Stage(Id),TEXT("kind"))==TEXT("photo")) TakePhoto(Id);
        else if (Id==0 && Done[0]==0)
        {
            bGettingParcel=true;PickupWait=0.f;
            ParcelHome=Pos(Stage(0))+FVector(0.,0.,67.3);
        }
        else Advance(Id);
        break;
    case Option::Stamp:
        Collected.Add(Id);
        Hint(TEXT("印记 · ")+Str(ChildAt(Play,TEXT("stamps"),Id),TEXT("label")),
            Collected.Num()==9?TEXT("收齐九处山城印记"):FString::Printf(TEXT("已盖章  %d / 9"),Collected.Num()));
        if (Marker==-Id-2) Marker=-1;
        HandTime=.8f; Fire(1,TEXT("stamp"),.74f);WriteState();break;
    default:Hint(TEXT("靠近街坊、印章或电梯"),TEXT("按 TAB 查看街区手记"),2.1f);break;
    }
}
void FSCRiver::Journey(float Dt)
{
    HandProp(Dt);
    if (TrialTime>=0.f)
    {
        TrialTime+=Dt;
        if (TrialTime>=6.87f) EndTrial();
    }
    if (!Crossing) Hero->Reach=HandTime>0.f?FMath::Sin(FMath::Min(1.f,HandTime/.82f)*PI):0.f;
    Hero->HandleTime=!Crossing && HandTime>0.f?.82f-HandTime:-1.f;
    Hero->Wave=FMath::Max(0.f,Hero->Wave-Dt*.92f);
    if (Panel==Screen::Talk && Folks.IsValidIndex(Talker))
    {
        PoseTimer+=Dt;
        auto& N=Folks[Talker];
        float Desired=(N.P-Hero->Feet()).Rotation().Yaw;
        Hero->SetActorRotation(FRotator(0,FMath::FixedTurn(Hero->GetActorRotation().Yaw,Desired,Dt*250.f),0));
        Hero->bAttending=true;
        Hero->FocusYaw=FMath::Clamp(FMath::FindDeltaAngleDegrees(Hero->GetActorRotation().Yaw,Desired),-11.f,11.f);
        Hero->FocusPitch=N.Pawn?FMath::Clamp(float(FMath::RadiansToDegrees(FMath::Atan2(N.P.Z+168.5*N.Pawn->StrideScale-Hero->Feet().Z-164.3,
            FMath::Max(61.,FVector::Dist2D(N.P,Hero->Feet()))))),-9.f,9.f):0.f;
        if (LineLeft<.15f && N.Pawn) N.Pawn->TalkAge=-1.f;
        if (ChatMode>=2 && LineLeft<-.58f) FinishTalk();
    }
    if (Car)
    {
        for (int32 I=0;I<Done.Num();++I)
        {
            Obj S=Stage(I);
            if (Str(S,TEXT("kind"))==TEXT("drive") && FVector::Dist(Pos(S),PlayerFeet())<=100.*Number(S,TEXT("radius"),10.))
            {
                Advance(I);Fire(2,TEXT("gate"),.49f,1.f+.04f*Done[I]);
            }
        }
    }
    const FVector P=PlayerFeet();
    FString Place;
    if (AtHome()) Place=TEXT("回声电台的家 · 沧白路");
    else if (P.Z>10000.) Place=TEXT("Vanso 全球总部 · 二十八楼");
    else if (P.X<-24800. && P.Y>-2880.) Place=TEXT("洪崖洞地下道");
    else if (P.X>20600.) Place=TEXT("临江连接道");
    else if (P.Z>3090.) Place=P.Y>6820.?TEXT("沧白路"):TEXT("十一楼 · 城市阳台");
    else if (P.Z>1020.) Place=TEXT("四楼 · 巴渝风味街");
    else if (P.Y>365. && P.X>12100. && P.X<13200.) Place=TEXT("一楼 · 洪崖石门");
    else if (P.Y<-2050. && P.X>-4500.) Place=TEXT("嘉陵江畔");
    else if (P.Y<-630. || P.X<-4500.) Place=TEXT("嘉陵江滨江路");
    else Place=TEXT("一楼 · 洪崖洞");
    if (Area!=Place) {Area=Place;LocationTime=3.3f;}
}
void FSCRiver::EventStep(float Dt)
{
    if (Challenge<0) return;
    const Obj E=Event(Challenge);
    const List& P=Items(E,TEXT("points"));
    if (!P.IsValidIndex(Gate)) {Challenge=-1;return;}
    if (Watch>=0.f) Watch+=Dt;
    if (!Car || FVector::Dist(PlayerFeet(),Triple(P[Gate]->AsArray()))>100.*Number(E,TEXT("radius"))) return;
    if (Gate==0) Watch=0.f;
    ++Gate;
    if (Gate<P.Num()) Fire(2,TEXT("gate"),.53f,1.f+(Gate%5)*.051f);
    else
    {
        bool Record=Best[Challenge]<=0.f || Watch<Best[Challenge];
        if (Record) Best[Challenge]=Watch;
        Hint(Str(E,TEXT("title"))+TEXT("   ")+DisplayTime(Watch),Record?TEXT("刷新个人纪录"):TEXT("个人最佳  ")+DisplayTime(Best[Challenge]),6.5f);
        UE_LOG(LogTemp,Display,TEXT("SC Timed run %d gates=%d time=%.2f"),Challenge,Gate,Watch);
        Fire(2,TEXT("completed"),.79f);
        Challenge=-1;Gate=0; Watch=-1.f;WriteState();
    }
}
void FSCRiver::TakePhoto(int32 Id)
{
    if (PhotoTime>=0.f || FScreenshotRequest::IsScreenshotRequested()) return;
    PhotoJob=Id;
    Snapshot=Frame;
    if (Id>=0)
    {
        const Obj S=Stage(Id);
        Snapshot.P=Items(S,TEXT("view")).Num()>=3?Pos(S,TEXT("view")):Pos(S)+FVector(0,0,159.);
        Snapshot.R=(Pos(S,TEXT("aim"))-Snapshot.P).Rotation();
        Snapshot.Fov=Number(S,TEXT("fov"),75.);
        Snapshot.Focus=FVector::Dist(Snapshot.P,Pos(S,TEXT("aim")));
        Snapshot.Aperture=6.3f;
        Hero->GetCharacterMovement()->StopMovementImmediately();
        Hero->SetActorHiddenInGame(true);
    }
    PhotoTime=0.f; bShot=false;
    PhotoPath=FPaths::ProjectSavedDir()/(bAuto?TEXT("Automation/Album"):TEXT("Album"));
    IFileManager::Get().MakeDirectory(*PhotoPath,true);
    PhotoPath=PhotoPath/FString::Printf(TEXT("Jialing_%s.png"),*FDateTime::Now().ToString(TEXT("%Y%m%d_%H%M%S_%s")));
}
void FSCRiver::PhotoStep(float Dt)
{
    if (PhotoTime<0.f) return;
    PhotoTime+=Dt;
    if (!bShot && PhotoTime>(PhotoJob>=0?.82f:.11f))
    {
        if (!RequestAlbum()) FScreenshotRequest::RequestScreenshot(PhotoPath,false,false,false);
        bShot=true;
        Fire(1,TEXT("shutter"),.69f);
    }
    if (bShot && !AlbumPending() && !FScreenshotRequest::IsScreenshotRequested() && PhotoTime>(PhotoJob>=0?1.08f:.32f))
    {
        bool Saved=IFileManager::Get().FileSize(*PhotoPath)>4096;
        if (Saved && PhotoJob==6)
        {
            const FString Dest=ExhibitFile();
            IFileManager::Get().MakeDirectory(*FPaths::GetPath(Dest),true);
            Saved=IFileManager::Get().Copy(*Dest,*PhotoPath,true)==COPY_OK;
        }
        if (PhotoJob>=0) Hero->SetActorHiddenInGame(false);
        if (!Saved) Hint(TEXT("保存照片遇到问题"),TEXT("请检查存档空间后重试"));
        else
        {
            Flash=.64f;
            if (PhotoJob>=0) Advance(PhotoJob);
            else Hint(TEXT("已保存到相册"),TEXT("Saved / Album"),2.35f);
        }
        UE_LOG(LogTemp,Display,TEXT("SC Photo saved=%d %s"),Saved,*PhotoPath);
        PhotoTime=-1.f;bShot=false;PhotoJob=-1;bCut=true;
    }
}

