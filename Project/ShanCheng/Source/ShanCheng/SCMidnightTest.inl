// Playback drives ordinary inputs. Never set checkpoint positions in validation.
bool NightStills=false;
TSet<FString> NightPictures;
void NightPlate(FSCRiver& G)
{
    const auto& S=G.Chase;
    if (!NightStills || !S.Active() || FScreenshotRequest::IsScreenshotRequested()) return;
    using SCNight::Beat;
    FString Name;
    if (S.Paused) Name=TEXT("Pause");
    else if (S.Phase==Beat::Ring && S.Time>.41f) Name=TEXT("Signal");
    else if (S.Phase==Beat::Call && S.VO==3 && S.SpeakLeft<1.64f) Name=TEXT("Radio");
    else if (S.Phase==Beat::Call && S.VO==2 && S.SpeakLeft<2.03f) Name=TEXT("City2066");
    else if (S.Phase==Beat::Call && S.VO==5 && S.SpeakLeft<1.52f) Name=TEXT("Receiver");
    else if (S.Phase==Beat::Eleven && S.Time>1.34f && S.Time<1.71f) Name=TEXT("Eleven");
    else if (S.Phase==Beat::Eleven && S.Time>4.07f) Name=TEXT("Eyes");
    else if (S.Phase==Beat::River && S.Time>3.13f) Name=TEXT("Quay");
    else if (S.Phase==Beat::Plaza && S.Time>6.23f) Name=TEXT("Plaza");
    else if (S.Phase==Beat::Quay && S.Time>6.62f && S.bRear) Name=TEXT("Turn");
    else if (S.Phase==Beat::Quay && S.Time>12.42f) Name=TEXT("Street");
    else if (S.Phase==Beat::LastCall && !S.Ready && S.Time>1.4f) Name=TEXT("Mic");
    else if (S.Phase==Beat::LastCall && S.Ready && S.FinalCount<8.5f) Name=TEXT("Choice");
    else if (S.Phase==Beat::Finale && S.VO==20 && S.SpeakLeft<1.44f) Name=TEXT("Reply");
    else if (S.Phase==Beat::Finale && S.VO==29 && S.SpeakLeft<1.4f) Name=TEXT("Message");
    else if (S.Phase==Beat::Rewind && S.Time>1.3f) Name=TEXT("Rewind");
    else if (S.Phase==Beat::End && S.Time>1.f) Name=TEXT("Ending");
    if (Name.IsEmpty() || NightPictures.Contains(Name)) return;
    NightPictures.Add(Name);
    const FString File=Folder/(Name+TEXT(".png"));
    FScreenshotRequest::RequestScreenshot(File,false,false,false);
    UE_LOG(LogTemp,Display,TEXT("SC Midnight screenshot %s at %.4f"),*File,Elapsed);
}
int32 NightCase=0,SeenBeat=-1,SeenStage=-1,NightAttempts=0,YSFlags=0,YSChoice=-1;
double NightStamp=0.,LastYSEcho=-1.,LastYSReport=0.,YSClosest=1.e6;
bool NightSent=false,YSLeft=false,YSCompleted=false;
FVector NightOrigin=FVector::ZeroVector;
TArray<int32> BeforeMidnight;
void MidnightInput(FSCRiver& G)
{
    using SCNight::Beat;
    auto& S=G.Chase;
    if (Elapsed<.35) return;
    const bool Alternate=NightCase==2 || NightCase==4 || NightCase==5;
    if (!NightSent)
    {
        NightOrigin=G.Hero->Feet();BeforeMidnight=G.Done;
        NightSent=true;G.Pad.StoryKey=!G.bMidnightDemo;G.bMidnightPending=G.bMidnightDemo;
        NightStamp=Elapsed;G.bHideHUD=false;
        return;
    }
    if (!S.Active())
    {
        if (YSLeft && !YSCompleted)
        {
            Check(FVector::Dist(G.Hero->Feet(),NightOrigin)<35.,TEXT("Midnight restored original pilot position"));
            Check(G.Done==BeforeMidnight && !G.bRobot && G.Hero==G.Pilot,TEXT("Midnight isolated from original journal and V01"));
            if (NightCase!=3)
            {
                Check(YSChoice==(Alternate?1:0),TEXT("Phone choice persisted through ending"));
                Check((YSFlags&7)==7,TEXT("All three chase sections completed with player movement"));
                Check((YSFlags&8)!=0,TEXT("Radio echo and recharge exercised"));
                if(NightCase==2 || NightCase==5) Check((YSFlags&16)!=0,TEXT("Caught, rewound and finished"));
                if(NightCase==4) Check((YSFlags&96)==96,TEXT("Timeout, replay and two distinct endings"));
            }
            YSCompleted=true;Duration=Elapsed+1.4;
        }
        else if(!YSLeft && Elapsed>NightStamp+1.)
        {
            Check(false,TEXT("Midnight failed to enter from free walk"));Duration=Elapsed;
        }
        return;
    }
    Segment=int32(S.Phase);
    if (SeenBeat!=Segment || S.Stage!=SeenStage)
    {
        SeenBeat=Segment;SeenStage=S.Stage;NightStamp=Elapsed;
        UE_LOG(LogTemp,Display,TEXT("SC YSQA t=%.3f stage=%d phase=%d p=%s"),Elapsed,S.Stage,Segment,*G.Hero->Feet().ToString());
        if (S.Phase==Beat::Ring)
        {
            Check(S.Unit && S.Unit->Style==33 && S.Unit!=G.Relay && G.Hero->Style==1,TEXT("Midnight separate receiver and radio host"));
            Check(G.Sets.Contains(TEXT("Move_Midnight")) && G.Glyphs.Contains(TCHAR(0x9165)),TEXT("Midnight transmitter mesh and subtitles"));
            if(G.W->AllowAudioPlayback())Check(G.PCM.Contains(TEXT("ys08")) && G.PCM.Contains(TEXT("ys_chase")),TEXT("Midnight speech and score loaded"));
        }
        if(S.Phase==Beat::Rewind)
        {
            if (NightCase==4 && !S.bReplayed && S.Stage==2 && S.FinalCount<=0.f) YSFlags|=32;
            YSFlags|=16;NightAttempts++;
            if(NightAttempts>3){Check(false,TEXT("Repeated catch in escape test"));Duration=Elapsed;return;}
        }
        if (S.Phase==Beat::Eleven || S.Phase==Beat::River || S.Phase==Beat::LastCall)
            Check(FVector::Dist2D(S.Bot,G.Hero->Feet())>310.,TEXT("Receiver separated at scene change"));
    }
    if (Elapsed-LastYSReport>1.04)
    {
        UE_LOG(LogTemp,Display,TEXT("SC YSQA pos t=%.3f phase=%d stage=%d index=%d dist=%.1f mob=%.1f q=%.1f p=%s"),
          Elapsed,Segment,S.Stage,S.Index,S.Range,S.Gap,S.Cool,*G.Hero->Feet().ToString());
        LastYSReport=Elapsed;
    }
    if (NightCase==3)
    {
        if (!S.Paused && S.Time>.8f) G.Pad.Back=true;
        if(S.Paused && Elapsed-NightStamp>1.52){G.Pad.Choice=1;YSLeft=true;}
        return;
    }
    if(S.Phase==Beat::Ring && S.Time>(NightCase==1?2.24f:.5f)) G.Pad.Talk=true;
    if(NightCase!=1 && NightCase!=5 && (S.Phase==Beat::Call || S.Phase==Beat::Eleven || S.Phase==Beat::River) && S.Time>.79f)G.Pad.Talk=true;
    if(S.Running())
    {
        YSFlags|=1<<S.Stage;
        if (S.Lock>0.f && S.Stage>0) YSClosest=FMath::Min(YSClosest,FVector::Dist2D(G.Hero->Feet(),S.Bot));
        if (NightCase==2 && !NightAttempts && S.Stage==0) return;
        if (NightCase==5 && !NightAttempts && S.Stage==1 && S.Time<8.f) return;
        if (S.bStation){G.Pad.Talk=G.Pad.Signal=true;return;}
        const bool Echo=(S.Gap<520.f && S.Stage>0) || (S.Stage==0 && S.Gap<149.f);
        if(Echo && S.Cool<=0.f && S.Time>.44f)
        {
            G.Pad.Jump=true;LastYSEcho=Elapsed;YSFlags|=8;
        }
        if (S.Stage==1 && S.Time>2.12f && S.Time<3.95f)G.Pad.Rear=true;
        if (S.Stage==2 && S.Time>5.94f && S.Time<7.91f)G.Pad.Rear=true;
        if (S.Time>.49f) {G.Pad.Run=true;G.Pad.Forward=1.f;}
        if(S.Time>40.){Check(false,TEXT("Midnight escape stalled"));Duration=Elapsed;}
    }
    if (S.Phase==Beat::Rewind && S.Time>2.94f) G.Pad.Talk=true;
    if (S.Phase==Beat::LastCall)
    {
        if(!S.Ready && S.Time>1.1f && NightCase!=1 && NightCase!=5)G.Pad.Talk=true;
        if (NightCase==4 && !(YSFlags&32)) return;
        if(S.Ready && S.FinalCount<(NightCase==1?5.96f:NightCase==5?2.03f:8.81f))G.Pad.Choice=Alternate && (NightCase!=4 || S.bReplayed)?1:0;
    }
    if (S.Phase==Beat::Finale && NightCase!=1 && NightCase!=5 && S.Time>2.93f)G.Pad.Talk=true;
    if (S.Phase==Beat::End && S.Time>2.66f)
    {
        Check(S.bWon && ((1<<S.Ending)&S.Memory)!=0,TEXT("Midnight ending unlocked"));
        Check(S.bWrote,TEXT("Separate ending file committed and loaded"));
        UE_LOG(LogTemp,Display,TEXT("SC Midnight closest passing distance %.1f cm"),YSClosest);
        Check(YSClosest>60. && YSClosest<500.,TEXT("Chase gives the runner room to pass the receiver"));
        if (NightCase==4 && !S.bReplayed)
        {
            Check(S.Ending==0 && S.Memory==1,TEXT("First ending before replay"));
            YSFlags|=64;
            G.Pad.Reset=true;
            return;
        }
        if (NightCase==4) Check(S.Memory==3 && S.bReplayed,TEXT("Replay unlocked second ending without losing first"));
        YSChoice=S.Ending;YSLeft=true;G.Pad.Talk=true;
    }
}
