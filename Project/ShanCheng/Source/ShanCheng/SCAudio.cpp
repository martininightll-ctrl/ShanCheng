#include "SCRiver.h"
#include "Components/AudioComponent.h"
#include "Camera/CameraActor.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Sound/SoundWaveProcedural.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"

using namespace SCX;
namespace SCRadio
{
static uint32 Word(const TArray<uint8>& D,int32 Offset)
{
    uint32 X=0;
    FMemory::Memcpy(&X,D.GetData()+Offset,4);return X;
}
}
void FSCRiver::StartAudio()
{
    Channels.SetNum(33);
    if (!W->AllowAudioPlayback())
    {
        UE_LOG(LogTemp,Warning,TEXT("SC Audio playback unavailable"));return;
    }
    const FString Dir=GameFile(TEXT("Audio"));
    TArray<FString> Entries;
    IFileManager::Get().FindFiles(Entries,*(Dir/TEXT("*.scpcm")),true,false);
    int64 Total=0;
    for (const auto& File:Entries)
    {
        TArray<uint8> Bytes;
        if (FFileHelper::LoadFileToArray(Bytes,*(Dir/File)) && Bytes.Num()>16 && SCRadio::Word(Bytes,0)==0x36314353
            && SCRadio::Word(Bytes,12)==(uint32)Bytes.Num()-16 && SCRadio::Word(Bytes,4)==24000 && SCRadio::Word(Bytes,8)>0)
        {
            Total+=Bytes.Num();
            const FString Name=FPaths::GetBaseFilename(File);
            if (Name.StartsWith(TEXT("cq_")) || (Name.StartsWith(TEXT("ys")) && Name.Len()==4))
            {
                TArray<uint8> Curves;
                if (FFileHelper::LoadFileToArray(Curves,*(Dir/(Name+TEXT(".scvis")))) &&
                    Curves.Num()==4*((Bytes.Num()-16+799)/800))
                    Articulation.Add(Name,MoveTemp(Curves));
                else UE_LOG(LogTemp,Warning,TEXT("SC Missing facial articulation %s"),*Name);
            }
            PCM.Add(Name,MoveTemp(Bytes));
        }
        else UE_LOG(LogTemp,Error,TEXT("SC Cannot preload sound %s"),*File);
    }
    UE_LOG(LogTemp,Display,TEXT("SC Audio loaded %d clips %.1f MB"),PCM.Num(),(double)Total/1048576.);
    UE_LOG(LogTemp,Display,TEXT("SC Speech curves loaded %d clips at 60 Hz"),Articulation.Num());
    const TCHAR* Loops[]={TEXT("traffic"),TEXT("water"),TEXT("market"),TEXT("rain"),TEXT("cascade"),TEXT("river")};
    for (int32 I=0;I<6;++I) Fire(6+I,Loops[I],.003f,1.f,true);
    const FVector Noodles(11912.,172.,141.),HotPot(12944.,1200.,123.);
    Fire(19,TEXT("kitchen"),.003f,1.f,true,&Noodles);
    Fire(20,TEXT("simmer"),.003f,1.f,true,&HotPot);
}
void FSCRiver::StopSound(int32 Channel)
{
    if (!Channels.IsValidIndex(Channel)) return;
    Voice& V=Channels[Channel];
    if (IsValid(V.Component))
    {
        V.Component->Stop();
        V.Component->DestroyComponent();
    }
    if (V.Buffer) Keep.RemoveSingleSwap(V.Buffer);
    if (V.Component) Keep.RemoveSingleSwap(V.Component);
    V=Voice();
}
float FSCRiver::Fire(int32 Channel,const FString& Name,float Volume,float PitchScale,bool Loop,const FVector* Position)
{
    if (!Channels.IsValidIndex(Channel) || PCM.IsEmpty()) return 0.f;
    const auto* DataBuffer=PCM.Find(Name);
    if (!DataBuffer)
    {
        UE_LOG(LogTemp,Warning,TEXT("SC Missing clip %s"),*Name);return 0.f;
    }
    StopSound(Channel);
    auto& V=Channels[Channel];
    const int32 OutChannels=(int32)SCRadio::Word(*DataBuffer,8);
    const int32 Bytes=DataBuffer->Num()-16;
    V.Rate=FMath::Max(PitchScale,.25f); V.Level=FMath::Max(.0002f,Volume);
    V.Left=(float)Bytes/(48000*OutChannels*V.Rate);
    V.Loop=Loop;V.Clip=Name;
    auto* Wave=NewObject<USoundWaveProcedural>(GetTransientPackage());
    Wave->SetSampleRate(24000);
    Wave->NumChannels=OutChannels;
    Wave->Duration=INDEFINITELY_LOOPING_DURATION;
    Wave->bLooping=false;
    Wave->VirtualizationMode=EVirtualizationMode::PlayWhenSilent;
    Wave->QueueAudio(DataBuffer->GetData()+16,Bytes);
    if (Loop && V.Left<1.5f) Wave->QueueAudio(DataBuffer->GetData()+16,Bytes);
    V.Buffer=Wave;
    auto* ChannelAudio=NewObject<UAudioComponent>(Camera);
    V.Component=ChannelAudio; Keep.Add(Wave); Keep.Add(ChannelAudio);
    ChannelAudio->bAutoActivate=false;
    ChannelAudio->bAutoDestroy=false;
    ChannelAudio->bAlwaysPlay=Channel==0;
    ChannelAudio->bShouldRemainActiveIfDropped=true;
    ChannelAudio->bAllowSpatialization=Position!=nullptr && OutChannels==1;
    ChannelAudio->bIsUISound=false;
    ChannelAudio->SetSound(Wave);
    ChannelAudio->RegisterComponent();
    if (Position)
    {
        ChannelAudio->SetWorldLocation(*Position);
        FSoundAttenuationSettings A;
        A.bAttenuate=true;A.bSpatialize=true;
        A.AttenuationShape=EAttenuationShape::Sphere;
        A.AttenuationShapeExtents=FVector(Channel>=19 ? 117 : 290,0,0);
        A.FalloffDistance=Channel>=19?693:1570;
        ChannelAudio->AdjustAttenuation(A);
    }
    ChannelAudio->SetPitchMultiplier(V.Rate);
    ChannelAudio->SetVolumeMultiplier(V.Level);
    ChannelAudio->Play(0.f);
    return V.Left;
}
void FSCRiver::Sound(float Dt)
{
    if (PCM.IsEmpty() || Channels.Num()<20) return;
    for (int32 I=0;I<Channels.Num();++I)
    {
        Voice& V=Channels[I];
        if (!V.Component || !V.Buffer) continue;
        if (I>=24 && Chase.Paused) continue;
        V.Left-=Dt;
        if (V.Loop)
        {
            const auto& Clip=PCM.FindChecked(V.Clip);
            if (V.Buffer->GetAvailableAudioByteCount()<int32(39000*V.Rate*SCRadio::Word(Clip,8)))
                V.Buffer->QueueAudio(Clip.GetData()+16,Clip.Num()-16);
        }
        else if (V.Left<-.35f && (V.Buffer->GetAvailableAudioByteCount()==0 || V.Left<-1.5f)) StopSound(I);
    }
    // Evaluate the precomputed vowel curves at the audio cursor. Keep a small lead
    // for articulation and avoid the large jumps between mixer block boundaries.
    auto LipSync=[&](ASCRider* Speaker,const Voice& V,float Envelope)
    {
        float Gap=Envelope,Purse=0.f,Stretch=0.f,Stress=0.f;
        const auto* Track=V.Buffer?Articulation.Find(V.Clip):nullptr;
        if (Track && Track->Num()>4 && V.Left>0.f)
        {
            const int32 SampleCount=Track->Num()/4;
            const float ClockFrame=SampleCount-V.Left*V.Rate*60.f;
            const float Cursor=SampleCount-V.Buffer->GetAvailableAudioByteCount()/800.f;
            const float Time=FMath::Clamp(Cursor+.381f*FMath::Clamp(ClockFrame-Cursor,-1.71f,1.71f)+.486f,0.f,float(SampleCount-1));
            const int32 Ix=FMath::FloorToInt(Time);
            const int32 Next=FMath::Min(SampleCount-1,Ix+1);
            auto Value=[&](int32 K)
            {
                return FMath::Lerp(float((*Track)[4*Ix+K]),float((*Track)[4*Next+K]),Time-Ix)/255.f;
            };
            Gap=Value(0)*.931f+.069f*Envelope;
            Purse=Value(1);Stretch=Value(2);Stress=Value(3);
        }
        Speaker->Mouth=FMath::FInterpTo(Speaker->Mouth,Gap,Dt,25.f);
        Speaker->LipRound=FMath::FInterpTo(Speaker->LipRound,Purse,Dt,22.8f);
        Speaker->LipSpread=FMath::FInterpTo(Speaker->LipSpread,Stretch,Dt,24.f);
        Speaker->Accent=FMath::FInterpTo(Speaker->Accent,Stress,Dt,14.f);
    };
    const bool Talking=(Panel==Screen::Talk && LineLeft>0.f) || (Chase.Active() && Chase.SpeakLeft>0.f);
    if (Chase.Active())
    {
        if (Chase.Speaker==TEXT("回声电台") && Chase.SpeakLeft>0.f) LipSync(Hero,Channels[24],.1f);
        else LipSync(Hero,Channels[23],0.f);
        if (Chase.Phase==SCNight::Beat::Finale && Chase.VO==20 && Chase.SpeakLeft>0.f)
            for (auto& N:Folks) if (N.Pawn && N.Pawn->StreetRole==8)
            {
                LipSync(N.Pawn,Channels[24],.12f);
                break;
            }
    }
    if (Talker>=0 && Folks.IsValidIndex(Talker) && Folks[Talker].Pawn)
    {
        auto* Actor=Folks[Talker].Pawn;
        auto& V=Channels[0];
        float Expression=0.f;
        if (V.Buffer)
        {
            const auto& Clip=PCM.FindChecked(V.Clip);
            int32 Finish=FMath::Clamp(Clip.Num()-V.Buffer->GetAvailableAudioByteCount(),16,Clip.Num());
            int32 Begin=FMath::Max(16,Finish-4128);
            int32 Count=(Finish-Begin)/2;
            const int16* D=reinterpret_cast<const int16*>(Clip.GetData()+Begin);
            double Amp=0.;
            for (int32 I=0;I<Count;I+=3) Amp+=(double)D[I]*D[I];
            if (Count>0 && V.Left>.03f)
                Expression=FMath::Clamp((float)FMath::Sqrt(Amp*3./Count)/6500.f-.06f,0.f,1.f);
        }
        LipSync(Actor,V,Expression);
    }
    const FVector Location=Frame.P;
    const bool Under=Location.X<-23900. && Location.Y>-3070.;
    const float Inside=Location.Y>520. && Location.Y<3060. && Location.Z<2420.?.59f:1.f;
    const float Windows=Car?.65f:1.f;
    if (Channels.IsValidIndex(22) && Channels[22].Component && Channels[22].Buffer)
    {
        Channels[22].Component->SetVolumeMultiplier(.38f*JetPulse+.011f);
        Channels[22].Component->SetPitchMultiplier(.822f+.165f*JetPulse+.142f*FMath::Clamp(Hero->MovementSpeed/611.f,0.f,1.f));
    }
    const bool Office=InStudio();
    const float Background=(Chase.Active()?.50f:1.f)*Windows*(Talking?.37f:1.f)*(Under?.22f:1.f)*(Office?.104f:1.f);
    if (!Chase.Active() && Done.IsValidIndex(5) && Done[5]>=5 && Office)
    {
        RepeatTour-=Dt;
        if (RepeatTour<=0.f && !Talking)
        {
            const FVector Lobby(3610.,11141.,14042.);
            Fire(21,TEXT("vanso_mix"),.43f,1.f,false,&Lobby);
            RepeatTour=48.f;
        }
    }
    auto Fader=[&](int32 I,float Gain,float Hz=1.f)
    {
        auto& V=Channels[I];
        if (!V.Component) return;
        float Goal=FMath::Max(Gain,.0002f);
        if (FMath::Abs(V.Level-Goal)>.0003f)
        {
            V.Level=FMath::Lerp(V.Level,Goal,Blend(Dt,Talking?6.3f:3.3f));
            V.Component->SetVolumeMultiplier(V.Level);
        }
        if (FMath::Abs(V.Rate-Hz)>.003f)
        {
            V.Rate=Hz; V.Component->SetPitchMultiplier(Hz);
        }
    };
    const float NearMarket=1.f-Ease(FMath::Max(0.f,FMath::Max((float)FMath::Abs(Location.X-9600.)-9500.f,(float)FMath::Abs(Location.Y-650.)-1030.f))/2370.f);
    const float NearWater=Ease((-Location.Y-1150.f)/1660.f)*(1.f-Ease(FMath::Abs(Location.Z)*.000145f));
    const float Falls=1.f-Ease((FVector::Dist(Location,FVector(-3070,55,425))-230.)/3680.);
    Fader(6,.207f*Background*Inside);
    Fader(7,(.043f+.40f*NearWater)*Background);
    Fader(8,.239f*NearMarket*Background);
    Fader(9,Rain*.341f*Background*Inside);
    Fader(10,.47f*Falls*Background);
    Fader(19,.408f*Background);
    Fader(20,.478f*Background);
    Fader(11,(bSilent || Chase.Active())?0.f:(Car?.272f:.204f)*(Talking?.44f:1.f));
    if (!!Car!=bAudioDriver)
    {
        bAudioDriver=!!Car;
        if (Car)
        {
            Fire(12,TEXT("engine"),.122f,1.f,true);
            Fire(13,TEXT("rev"),.03f,1.f,true);
            Fire(14,TEXT("spin"),.002f,1.f,true);
            Fire(15,TEXT("skid"),.002f,1.f,true);
            Fire(16,TEXT("ignite"),.44f,Car->bUtility?.92f:1.f);
        }
        else for (int32 I=12;I<=16;++I) StopSound(I);
    }
    if (Car)
    {
        const float Revs=Car->Motor()->GetEngineRotationSpeed();
        const float Gas=FMath::Abs(Pad.Forward);
        const float Speed=FMath::Abs(Car->SpeedKmh());
        const float Mix=FMath::Clamp((Revs-790.f)/(Car->bUtility?4700.f:6140.f),0.f,1.f);
        CurrentPitch=FMath::FInterpTo(CurrentPitch,Mix,Dt,13.5f);
        const float Gain=(Under?.763f:.536f)*(.83f+Gas*.21f)*(Car->bUtility?.95f:1.f);
        const float High=Ease((CurrentPitch-.19f)*2.38f);
        Fader(12,Gain*(1.f-.85f*High),.93f+CurrentPitch*1.65f);
        Fader(13,Gain*(.06f+.94f*High),.62f+CurrentPitch*1.17f);
        Fader(14,.36f*FMath::Clamp(Speed*.0121f,0.f,1.14f)*(1+Wet*.39f),.764f+Speed*.005f);
        const float Slip=FMath::Abs(FVector::DotProduct(Car->GetVelocity(),Car->GetActorRightVector()));
        Fader(15,.52f*Ease((Slip-182.f)/375.f)+((Car->bBraking && Speed>32.f && Pad.Brake)?.256f:0.f),.881f+Speed*.0026f);
    }
    else if (!Crossing && !Hero->bFallingNow)
    {
        const float Step=FMath::Lerp(71.f,132.f,Ease((Hero->MovementSpeed-154.f)/333.f));
        bool OnStair=Hero->StairWeight>.56f;
        bool Beat=OnStair?Hero->LastStairSound>HeroStep+6.2f:Hero->WalkDistance>HeroStep+Step;
        if (Beat || (Hero->LandingAge<Dt*1.05f && HeroStep<=Hero->WalkDistance))
        {
            HeroStep=Hero->WalkDistance;
            ShoeSpray(Hero->LandingAge<Dt*1.05f);
            const FVector P=Hero->Feet();
            FString Material=(P.Z>1040. && P.Z<1600.) || Office?TEXT("wood"):TEXT("boots");
            const float Gain=OnStair?.256f:Hero->MovementSpeed>325.f?.46f:.32f;
            Fire(4+(ShoeIndex&1),bRobot?TEXT("servostep"):Material+FString::FromInt((ShoeIndex*3)%4),Gain,RNG.FRandRange(.905f,1.15f));
            if (Wet>.49f && Material==TEXT("boots") && P.Y<86. && RNG.FRand()<Wet*.45f)
                Fire(17,TEXT("water")+FString::FromInt(ShoeIndex%4),Gain*.54f,.97f);
            ++ShoeIndex;
        }
    }
    // Attract the player at conversational range and leave enough space between
    // calls. Either artist can be approached during their performance.
    if (Shouter>=0 && Folks.IsValidIndex(Shouter) && Folks[Shouter].Pawn)
    {
        auto& Caller=Folks[Shouter];
        auto& V=Channels[18];
        if (V.Buffer && V.Left>.05f)
        {
            const auto& Clip=PCM.FindChecked(V.Clip);
            int32 End=FMath::Clamp(Clip.Num()-V.Buffer->GetAvailableAudioByteCount(),16,Clip.Num());
            const int32 Begin=FMath::Max(16,End-3936);
            const int16* Samples=reinterpret_cast<const int16*>(Clip.GetData()+Begin);
            const int32 Num=(End-Begin)/2;
            double Amp=0.;
            for (int32 K=0;K<Num;K+=4) Amp+=(double)Samples[K]*Samples[K];
            const float Drive=Num?FMath::Clamp((float)FMath::Sqrt(Amp*4./Num)/6130.f-.04f,.0f,.938f):0.f;
            LipSync(Caller.Pawn,V,Drive);
        }
        else
        {
            Caller.Pawn->Mouth=0.f;Caller.Pawn->TalkAge=-1.f;Shouter=-1;
        }
    }
    if (!Chase.Active() && Shouter<0 && Age>1.9f && !Talking && !Car && !Crossing && Panel==Screen::World && Channels[18].Left<0.04f)
    {
        for (int32 J=Done.Num();J<Folks.Num();++J)
        {
            auto& N=Folks[J];
            if (!N.Pawn || (N.Chat!=12 && N.Chat!=13) || Age<N.CallAfter ||
                FVector::DistSquared(N.P,PlayerFeet())>470.*470.) continue;
            const Obj Quip=ChildAt(Play,TEXT("chats"),N.Chat+5);
            const FVector Source=N.P+FVector(0.,0.,156.*N.Scale);
            if (!Quip || Fire(18,Str(Quip,TEXT("clip")),.683f,1.f,false,&Source)<.06f) continue;
            N.Pawn->TalkAge=0.f;N.Greeting=.78f;N.CallAfter=Age+73.f;
            Shouter=J;AmbientDelay=9.f;
            UE_LOG(LogTemp,Display,TEXT("SC Performer %s called %s"),*Str(N.Info,TEXT("name")),*Str(Quip,TEXT("clip")));
            break;
        }
    }
    AmbientDelay-=Dt;
    if (!Chase.Active() && AmbientDelay<0.f && !Talking && !Car && Panel==Screen::World && !Crossing)
    {
        AmbientDelay=RNG.FRandRange(7.8f,16.4f);
        int32 Index=RNG.RandRange(0,7);
        int32 Near=-1;
        for (int32 I=Done.Num();I<Folks.Num();++I)
        {
            if (Folks[I].Pawn && Folks[I].Pawn->StreetRole!=0) continue;
            const float Distance=FVector::Dist(Folks[I].P,Location);
            if (Distance<433.f || Distance>1150.f) continue;
            Near=I;if (RNG.FRand()<.29f) break;
        }
        if (Near>=0)
        {
            auto& N=Folks[Near];
            Index=N.bWoman?(Index%4)*2:1+(Index%3)*2;
            if (Index==0 && NearMarket<.8f) Index=6;
            if (Index==4 && NearWater<.35f) Index=2;
            const Obj Line=ChildAt(Play,TEXT("ambience"),Index);
            FVector L=N.P+FVector(0,0,154.);
            Fire(18,Str(Line,TEXT("clip")),.386f,1.f,false,&L);
        }
    }
}

