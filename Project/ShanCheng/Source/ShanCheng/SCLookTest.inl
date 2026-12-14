// Opt-in packaged test. Never sends desktop events or writes to a player slot.
// Exercises the actual PlayerController key path as well as raw mouse / stick samples.
double ViewWait=0.,ViewWorld=0.;
int32 HeldValue=0;
float ViewYaw=0.f,ViewPitch=0.f,ViewClock=0.f,ViewFov=0.f;
FVector ViewOrigin=FVector::ZeroVector;
void ViewInput(FSCRiver& G,const Control& Keys,float Dt)
{
    using L=LookSettings;
    using U=LookPanel;
    if (Elapsed<ViewWait)
    {
        // Preserve the actual key state on every frame while the repeat timer runs.
        if (!G.bRemoteDemo && !G.bMidnightDemo && Step==7) G.Pad.HeldDirection=Keys.HeldDirection;
        return;
    }
    auto& V=G.Sensitivity;
    auto& M=G.ViewMenu;
    auto& P=G.Pad;
    auto Key=[&](const FKey& K,EInputEvent Event)
    {
        G.PC->InputKey(FInputKeyEventArgs(G.W->GetGameViewport()->GetGameViewport(),
            FInputDeviceId::CreateFromInternalId(0),K,Event,Event==IE_Pressed?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    auto Photo=[&](const TCHAR* File)
    {
        FScreenshotRequest::RequestScreenshot(Folder/File,false,false,false);
        ViewWait=Elapsed+.23;
    };
    auto Capture=[&]()
    {
        ViewOrigin=G.Hero->Feet();ViewYaw=G.Yaw;ViewPitch=G.Pitch;ViewFov=G.Zoom;
        ViewClock=G.Chase.Time;ViewWorld=G.W->GetTimeSeconds();
    };
    auto Drag=[&](int32 I,int32 Percent,bool Click)
    {
        P.Pointer=P.MouseDown=true;P.Click=Click;
        P.PointerX=U::Rail+U::Length*L::Fraction(I,Percent);
        P.PointerY=U::Top+U::Pitch*I+U::RowH*.5f;
    };
    auto Defaults=[&](){return V.Value[0]==150 && V.Value[1]==100 && V.Value[2]==100 && V.Value[3]==100 && V.Value[4]==150;};
    auto Remembered=[&](){return V.Value[0]==210 && V.Value[1]==130 && V.Value[2]==85 && V.Value[3]==60 && V.Value[4]==115;};
    auto Near=[](double A,double B){return FMath::Abs(A-B)<.006;};
    auto Turned=[&](float H,float Vertical)
    {
        return Near(FMath::FindDeltaAngleDegrees(ViewYaw,G.Yaw),H) && Near(G.Pitch-ViewPitch,Vertical);
    };
    if (G.bRemoteDemo)
    {
        switch (Step++)
        {
        case 0:
            Check(Remembered() && G.HasRobot() && !G.bRobot,TEXT("View preferences survive a new process and remote launch"));
            P.Robot=true;break;
        case 1:
            Check(G.bRobot && G.Relay==G.Hero,TEXT("Remote player connected to V01"));
            Capture();P.MX=20;P.MY=-10;break;
        case 2:
            Check(Turned(20*2.1f*.165f,-10*2.1f*.147f),TEXT("V01 uses the saved two-axis mouse gain"));
            P.Settings=true;break;
        case 3:
            Check(M.Open && G.W->IsPaused() && G.bRobot,TEXT("V01 menu captured without disconnecting"));
            Photo(TEXT("Remote.png"));break;
        case 4:
            P.Pointer=P.Click=true;P.PointerX=U::ResetX+40;P.PointerY=U::Buttons+24;break;
        case 5:
            Check(Defaults(),TEXT("Clickable restore action restores all five values"));
            P.Confirm=true;break;
        case 6:
            G.ReadSettings();
            Check(!M.Open && Defaults() && G.bRobot,TEXT("Remote mode saves camera without replacing the campaign"));
            Exit(G);break;
        }
        return;
    }
    if (G.bMidnightDemo)
    {
        switch (Step++)
        {
        case 0:
            Check(Defaults(),TEXT("New process loads restored defaults"));
            G.bMidnightPending=true;break;
        case 1:
            Check(G.Chase.Active(),TEXT("Story launcher enters the call"));
            P.Back=true;break;
        case 2:
            Check(G.Chase.Paused,TEXT("Pause on the incoming call"));
            Capture();Photo(TEXT("StoryPause.png"));break;
        case 3:
            P.Choice=2;break;
        case 4:
            Check(M.Open && G.W->IsPaused() && G.Chase.Paused,TEXT("Story pause menu opens camera preferences"));
            P.Zoom=1;P.Reset=false;P.Signal=true;P.Jump=true;P.StoryKey=true;P.Right=1;break;
        case 5:
            Check(V.Value[0]==155 && G.Chase.Paused && Near(G.Chase.Time,ViewClock),TEXT("No echo, story exit or time advance while adjusting"));
            P.Back=true;break;
        case 6:
            Check(G.Chase.Paused && !M.Open && !G.W->IsPaused(),TEXT("Back returns to the story pause menu"));
            G.ReadSettings();Check(V.Value[0]==155,TEXT("Story launcher persists an independent sensitivity"));
            P.Choice=0;break;
        case 7:
            Check(!G.Chase.Paused && G.Chase.Active(),TEXT("Story resumes at the same beat"));
            P.Settings=true;break;
        case 8:
            Check(M.Open && !G.Chase.Paused,TEXT("Direct shortcut inside story"));P.Back=true;break;
        case 9:
            Check(!M.Open && !G.W->IsPaused() && G.Chase.Active() && !G.Chase.Paused,TEXT("Direct close resumes live story"));
            Exit(G);break;
        }
        return;
    }
    switch (Step++)
    {
    case 0:
        Check(Defaults(),TEXT("Fresh profile has 150 percent mouse and stick, other rates 100"));
        Check(G.ViewPath().Contains(TEXT("Automation/CheckCamera_")),TEXT("QA profile is isolated"));
        Capture();P.MX=20;P.MY=-10;break;
    case 1:
        Check(Turned(20*1.5f*.165f,-10*1.5f*.147f),TEXT("Walking mouse yaw and pitch both 50 percent faster"));
        G.bHideHUD=true;
        Key(EKeys::F6,IE_Pressed);break;
    case 2:
        Check(Keys.Settings,TEXT("F6 reaches controller key binding"));
        Key(EKeys::F6,IE_Released);P.Settings=true;Capture();break;
    case 3:
        Check(M.Open && M.WorldPaused && G.W->IsPaused() && G.PC->bShowMouseCursor,TEXT("Settings captures cursor and pauses the world even with hidden HUD"));
        ViewWorld=G.W->GetTimeSeconds();
        Photo(TEXT("Camera.png"));break;
    case 4:
        Check(Near(ViewWorld,G.W->GetTimeSeconds()),TEXT("Simulation clock is frozen during menu hold"));
        Key(EKeys::Gamepad_DPad_Down,IE_Pressed);break;
    case 5:
        Check(Keys.Following,TEXT("Paused controller receives D-pad down"));
        Key(EKeys::Gamepad_DPad_Down,IE_Released);P.Following=true;
        Key(EKeys::Right,IE_Pressed);break;
    case 6:
        Check(M.Row==1,TEXT("D-pad selects the follow row"));
        Check(Keys.More && Keys.HeldDirection==1,TEXT("Right arrow reaches the paused controller"));
        P.More=Keys.More;P.HeldDirection=Keys.HeldDirection;P.MX=1000;P.Jump=true;P.Robot=true;P.StoryKey=true;P.Photo=true;
        ViewWait=Elapsed+.41;break;
    case 7:
        Check(Keys.HeldDirection==1 && V.Value[1]>=105 && V.Value[1]%5==0,TEXT("Held arrow advances by five-point steps"));
        P.HeldDirection=Keys.HeldDirection;
        Key(EKeys::Right,IE_Released);Key(EKeys::MouseScrollDown,IE_Pressed);break;
    case 8:
        Check(V.Value[1]>=110,TEXT("Held direction repeats on wall clock while paused"));
        Check(!G.bRobot && G.Panel==Screen::World && !G.Chase.Active() && Near(G.Zoom,ViewFov) &&
            Turned(0,0) && FVector::Distance(G.Hero->Feet(),ViewOrigin)<1.,TEXT("Menu consumes world and camera input"));
        Check(Keys.Zoom==-1.f && Keys.HeldDirection==0,TEXT("Mouse wheel reaches the paused controller"));
        Key(EKeys::MouseScrollDown,IE_Released);HeldValue=V.Value[1];
        P.Zoom=Keys.Zoom;break;
    case 9:
        Check(V.Value[1]==HeldValue-5 && Near(G.Zoom,ViewFov),TEXT("Wheel decrements selected row without zooming"));
        Drag(0,10,true);P.PointerX=U::Rail;break;
    case 10:
        Check(V.Value[0]==20 && M.Dragging,TEXT("Click reaches minimum"));
        Drag(0,320,false);break;
    case 11:
        Check(V.Value[0]==300,TEXT("Drag clamps at maximum outside rail"));
        Drag(0,100,false);break;
    case 12:
        Check(V.Value[0]==100,TEXT("Dragging returns exactly to the original 100 percent response"));
        P.Reset=true;break;
    case 13:
        Check(Defaults() && !M.Dragging,TEXT("R restores 150 percent without a world reset"));
        Drag(0,210,true);break;
    case 14: break;
    case 15: Drag(1,130,true);break;
    case 16: break;
    case 17: Drag(2,85,true);break;
    case 18: break;
    case 19: Drag(3,60,true);break;
    case 20: break;
    case 21: Drag(4,115,true);break;
    case 22: ViewWait=Elapsed+.43;break;
    case 23: break;
    case 24:
        Check(Remembered() && !M.Failed && !M.Dirty && IFileManager::Get().FileExists(*G.ViewPath()),TEXT("All five slider values autosave to disk while paused"));
        Photo(TEXT("Sliders.png"));break;
    case 25:
        P.Pointer=P.Click=true;P.PointerX=U::SaveX+32;P.PointerY=U::Buttons+26;break;
    case 26:
        Check(!M.Open && !G.W->IsPaused() && !G.PC->bShowMouseCursor && G.bHideHUD,TEXT("Clicking save restores relative control and original HUD state"));
        P.MX=-1200;P.MY=900;G.bHideHUD=false;break;
    case 27:
        Check(Turned(0,0),TEXT("Pointer recapture cannot spin the camera"));
        V.Reset();G.ReadSettings();
        Check(Remembered(),TEXT("Disk round trip keeps independent rates"));
        {
            auto Track=[&](int32 Percent)
            {
                V.Set(L::Follow,Percent);
                G.FollowView.R.Yaw=G.Yaw-30.f;
                G.AimPivot=G.Hero->Feet()+FVector(-100,0,151.);
                G.bCut=false;
                G.FrameStep(1.f/60.f);
                return FVector2D(G.AimPivot.X-G.Hero->Feet().X+100.,30.-FMath::Abs(G.FollowView.R.Yaw-G.Yaw));
            };
            const auto Slow=Track(50),Base=Track(100),Fast=Track(200);
            Check(Slow.X<Base.X && Base.X<Fast.X && Slow.Y<Base.Y && Base.Y<Fast.Y &&
                Near(Base.Y,11.),FString::Printf(TEXT("Follow at 50/100/200 percent after 1/60 s XY cm=%.2f/%.2f/%.2f yaw=%.2f/%.2f/%.2f"),
                Slow.X,Base.X,Fast.X,Slow.Y,Base.Y,Fast.Y));
            V.Set(L::Follow,130);
            G.bCut=true;
        }
        Capture();P.MX=20;P.MY=-10;break;
    case 28:
        Check(Turned(20*2.1f*.165f,-10*2.1f*.147f),TEXT("Custom mouse gain affects both world axes"));
        Capture();P.StickX=.25f;P.StickY=.2f;ViewClock=Dt;break;
    case 29:
        Check(Turned(.25f*735.f*ViewClock*1.15f*.165f,.2f*503.f*ViewClock*1.15f*.147f),TEXT("Right stick uses its own frame-rate compensated gain"));
        P.Back=true;break;
    case 30:
        Check(G.Panel==Screen::Leave,TEXT("Esc menu reachable"));
        Photo(TEXT("Options.png"));break;
    case 31:
        P.Choice=2;break;
    case 32:
        Check(M.Open && G.Panel==Screen::Leave,TEXT("Third menu item opens camera options"));
        P.Back=true;break;
    case 33:
        Check(!M.Open && G.Panel==Screen::Leave,TEXT("Esc preserves the launch menu"));
        P.Back=true;break;
    case 34:
        P.Photo=true;break;
    case 35:
        Check(G.Panel==Screen::Photo,TEXT("Photo view activated"));P.Settings=true;break;
    case 36:
        Check(M.Open && G.Panel==Screen::Photo,TEXT("Settings overlay available during photo framing"));
        P.Back=true;break;
    case 37:
        Check(G.Panel==Screen::Photo && !M.Open && G.PhotoTime<0,TEXT("Closing settings does not take a photo"));break;
    case 38:
        ViewYaw=G.Snapshot.R.Yaw;ViewPitch=G.Snapshot.R.Pitch;
        P.MX=20;P.MY=10;break;
    case 39:
        Check(Near(G.Snapshot.R.Yaw-ViewYaw,20*2.1*.115) && Near(G.Snapshot.R.Pitch-ViewPitch,10*2.1*.109),TEXT("Photo rotation uses custom mouse gain"));
        ViewOrigin=G.Snapshot.P;ViewClock=Dt;
        P.Forward=1;break;
    case 40:
        Check(Near(FVector::Dist(G.Snapshot.P,ViewOrigin),165.*.60*ViewClock),TEXT("Photo translation has its own independent speed"));
        P.Photo=true;break;
    case 41:
        if (G.Cars.IsEmpty()) {Check(false,TEXT("Playable cars required"));Exit(G);return;}
        G.Car=G.Cars[0];G.Hero->Ride(true,false);G.Hero->SitAmount=1.f;
        G.PC->Possess(G.Car);G.Car->Park(false);G.bCut=true;break;
    case 42:
        Capture();P.MX=20;P.MY=-10;break;
    case 43:
        Check(Turned(20*2.1f*.143f,-10*2.1f*.147f),TEXT("External vehicle camera uses custom gain"));
        P.SeatView=true;break;
    case 44:
        Check(G.bInCab,TEXT("First-person vehicle view available"));P.Settings=true;break;
    case 45:
        Check(M.Open && G.bInCab && G.W->IsPaused(),TEXT("In-car settings pause physics"));
        ViewOrigin=G.Car->GetActorLocation();ViewWait=Elapsed+.32;break;
    case 46:
        Check(FVector::Dist(ViewOrigin,G.Car->GetActorLocation())<.02,TEXT("Car stays put while panel is open"));
        P.Settings=true;break;
    case 47: break;
    case 48:
        P.MX=20;P.MY=-10;break;
    case 49:
        Check(Near(G.CabYaw,20*2.1*.135) && Near(G.CabPitch,-10*2.1*.124),TEXT("Cockpit yaw and pitch use custom gain"));
        Check(Remembered() && !M.Open && !G.W->IsPaused(),TEXT("Final values still active after changing modes"));
        P.Forward=1;ViewWorld=Elapsed;break;
    case 50:
    {
        P.Forward=1;
        if (G.Car->SpeedKmh()<4.f && Elapsed-ViewWorld<5.) {--Step;break;}
        P.Forward=0;
        auto Return=[&](int32 Percent)
        {
            V.Set(L::Center,Percent);G.CabYaw=30.f;G.CabDelay=-1.f;
            G.FrameStep(1.f/60.f);
            return 30.f-G.CabYaw;
        };
        const float Slow=Return(25),Base=Return(100),Fast=Return(200);
        Check(G.Car->SpeedKmh()>3.f && Near(Slow,.7) && Near(Base,2.8) && Near(Fast,5.6),
              FString::Printf(TEXT("Driving %.2f kmh at 25/100/200 percent return per 1/60 s = %.2f/%.2f/%.2f deg"),
              G.Car->SpeedKmh(),Slow,Base,Fast));
        V.Set(L::Center,85);
        P.Settings=true;break;
    }
    case 51:
        ViewOrigin=G.Car->GetActorLocation();ViewWait=Elapsed+.36;break;
    case 52:
        Check(M.Open && G.W->IsPaused() && FVector::Dist(ViewOrigin,G.Car->GetActorLocation())<.02,
            TEXT("Opening preferences while driving freezes the moving Chaos vehicle"));
        P.Back=true;break;
    case 53:
        Check(!M.Open && !G.W->IsPaused() && Remembered(),TEXT("Vehicle resumes without losing camera preferences"));
        Exit(G);break;
    }
}
