#include "SCRiver.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/FileHelper.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonWriter.h"
#include "Templates/UnrealTypeTraits.h"

using namespace SCX;

ASCPlayer::ASCPlayer()
{
    bAutoManageActiveCameraTarget=false;
    PrimaryActorTick.bTickEvenWhenPaused=true;
    bShowMouseCursor=false;
    bEnableClickEvents=false;
    bEnableMouseOverEvents=false;
}
void ASCPlayer::BeginPlay()
{
    Super::BeginPlay();
    if (!IsLocalPlayerController() || !GetWorld()->IsGameWorld()) return;
    FInputModeGameOnly In;
    In.SetConsumeCaptureMouseDown(false);
    SetInputMode(In);
    River=MakeShared<FSCRiver>();
}
void ASCPlayer::PlayerTick(float DeltaSeconds)
{
    Super::PlayerTick(DeltaSeconds);
    TSharedPtr<FSCRiver> Active=River;
    if (!Active || Active->bExitAsked) return;
    if (!Active->PC && GetPawn())
    {
        if (!Active->Begin(this))
        {
            UE_LOG(LogTemp,Error,TEXT("SC Cannot start session. Assemble Hongyadong and check the content log."));
            Active->bExitAsked=true;
            if (FParse::Param(FCommandLine::Get(),TEXT("unattended"))) FPlatformMisc::RequestExitWithStatus(false,4);
        }
    }
    if (Active->bReady) Active->Tick(DeltaSeconds);
    // Let the settings panel process keys while the world and Chaos are paused.
    bShouldPerformFullTickWhenPaused=Active->ViewMenu.Open;
}
void ASCPlayer::UpdateCameraManager(float DeltaSeconds)
{
    // Chaos commits its pose during EndPhysics. The controller's PlayerTick
    // precedes it. Resolve mounts here, immediately before UE reads the POV.
    if (River && River->bReady && !River->bExitAsked) River->SyncView();
    Super::UpdateCameraManager(DeltaSeconds);
}
void ASCPlayer::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (River && River->PC) River->End();
    River.Reset();
    Super::EndPlay(EndPlayReason);
}
bool FSCRiver::Begin(ASCPlayer* Owner)
{
    PC=Owner;W=PC->GetWorld();Hero=Cast<ASCRider>(PC->GetPawn());
    if (!Hero || !W) return false;
    FString File;
    if (!FFileHelper::LoadFileToString(File,*GameFile(TEXT("Hongyadong.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(File),Data)) return false;
    Play=Child(Data,TEXT("play"));
    if (!Play || Items(Play,TEXT("jobs")).Num()!=8 || Items(Play,TEXT("lifts")).Num()!=7 || !Child(Play,TEXT("home"))) return false;
    Start=Pos(Play,TEXT("start"));
    const TCHAR* Cmd=FCommandLine::Get();
    bDebug=FParse::Param(Cmd,TEXT("SCDebug"));
    bMidnightDemo=FParse::Param(Cmd,TEXT("SCMidnight"));
    bRemoteDemo=FParse::Param(Cmd,TEXT("SCRemoteDemo"));
    bAuto=bDebug || FParse::Param(Cmd,TEXT("SCTest")) || FParse::Param(Cmd,TEXT("SCCapture")) ||
        FParse::Param(Cmd,TEXT("SCReview")) || FParse::Param(Cmd,TEXT("SCPerf")) || FParse::Param(Cmd,TEXT("SCValidate"));
    bViewTest=bAuto && FParse::Param(Cmd,TEXT("SCViewTest"));
    bMidnightPending=bMidnightDemo && !bAuto && !bRemoteDemo;
    ReadSettings();
    FActorSpawnParameters Spawn;
    Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    Camera=W->SpawnActor<ACameraActor>(ACameraActor::StaticClass(),Start,FRotator::ZeroRotator,Spawn);
    if (!Camera) return false;
    Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
    Camera->GetCameraComponent()->bUsePawnControlRotation=false;
    PC->SetViewTarget(Camera);
    for (TActorIterator<AActor> It(W);It;++It)
    {
        if (It->Tags.IsEmpty()) continue;
        if (auto* Instances=Cast<UInstancedStaticMeshComponent>(It->GetRootComponent()))
            for (FName Key:It->Tags) Sets.Add(Key,Instances);
    }
    if (auto* Cabinet=Sets.FindRef(TEXT("Move_Midnight"))) Cabinet->SetVisibility(false,true);
    Obj UI=Child(Play,TEXT("ui"));
    if (UI)
    {
        Font=LoadObject<UTexture2D>(nullptr,*Str(UI,TEXT("asset")));
        if (Font) Keep.Add(Font);
        const FString Letters=Str(UI,TEXT("glyphs"));
        for (int32 I=0;I<Letters.Len();++I) Glyphs.Add(Letters[I],I);
        Cell=Number(UI,TEXT("cell"),64.); Columns=(int32)Number(UI,TEXT("cols"),32.);
        AtlasSize=Number(UI,TEXT("w"),2048.);
    }
    if (!Font || Glyphs.IsEmpty()) UE_LOG(LogTemp,Error,TEXT("SC Localized type atlas unavailable."));
    for (const auto& V:Items(Play,TEXT("people")))
    {
        Obj Spec=V->AsObject();
        int32 I=(int32)Number(Spec,TEXT("id"));
        FString Path=FString::Printf(TEXT("/Game/ShanCheng/People/SK_Rig%02d.SK_Rig%02d"),I,I);
        if (auto* Body=LoadObject<USkeletalMesh>(nullptr,*Path))
        {
            Bodies.Add(I,Body); Scales.Add(I,(float)Number(Spec,TEXT("scale"),1.)); Keep.Add(Body);
        }
        else {UE_LOG(LogTemp,Error,TEXT("SC Missing actor %s"),*Path);return false;}
    }
    if (Bodies.Contains(1)) Hero->Dress(1,Bodies[1],Scales[1],false);
    for (const auto& Spec:Items(Play,TEXT("stairs")))
    {
        const Obj J=Spec->AsObject();
        const FVector A=Pos(J,TEXT("a")), B=Pos(J,TEXT("b"));
        const int32 Count=FMath::RoundToInt(Number(J,TEXT("n")));
        if (Count<=0 || B.Z<=A.Z) continue;
        FSCFlight& F=Hero->Flights.AddDefaulted_GetRef();
        F.Start=A;F.Length=FVector::Dist2D(A,B); F.Treads=Count;
        F.Along=(B-A).GetSafeNormal2D();
        F.Across=FVector::CrossProduct(FVector::UpVector,F.Along);
        F.Run=F.Length/Count; F.Height=(B.Z-A.Z)/Count;
        F.Width=Number(J,TEXT("width"),1.8)*100.f;
    }
    Pilot=Hero;
    Hero->PlaceFeet(Start,27.f);
    Yaw=26.f;Pitch=-8.f;
    ReadState();
    BuildRoads();
    Parking();
    Town();
    InitLighting();
    StartEffects();
    StartAudio();
    FilmBegin();
    SetWeather(.016f,true);
    FrameStep(.016f);
    LocalLights(.016f);
    bReady=true;
    UE_LOG(LogTemp,Display,TEXT("SC Ready %s hero=%s people=%d vehicles=%d traffic=%d lights=%d type=%d"),
        *Str(Play,TEXT("title")),*Hero->GetName(),Folks.Num(),Cars.Num(),Traffic.Num(),Lamps.Num(),Glyphs.Num());
    return true;
}
void FSCRiver::End()
{
    if (bReady && ViewMenu.Dirty) SaveSettings();
    if (bReady) WriteState();
    bReady=false;
    UnbindJets();
    FilmFinish();
    for (int32 I=0;I<Channels.Num();++I) StopSound(I);
    FX.Reset();
    Keep.Reset();
}
static FString JournalPath(bool Automated)
{
    if (!Automated) return FPaths::ProjectSavedDir()/TEXT("SaveGames/River.json");
    // Validation goes through the same serializer, writer, and atomic rename as
    // a player save. Never let a diagnostic run see or change the player's slot.
    if (!FParse::Param(FCommandLine::Get(),TEXT("SCValidate"))) return FString();
    static const FString Unique=FGuid::NewGuid().ToString(EGuidFormats::Digits);
    return FPaths::ProjectSavedDir()/TEXT("Automation")/(TEXT("CheckRiver_")+Unique+TEXT(".json"));
}
void FSCRiver::ReadState()
{
    Done.Init(-1,Items(Play,TEXT("jobs")).Num());
    Best.Init(0.f,1+Items(Play,TEXT("drives")).Num());
    Met.Reset();Collected.Reset();
    if (bMidnightDemo) {bHelp=false;return;}
    if (bRemoteDemo)
    {
        // An explicitly selected, temporary training session never reads or writes the campaign.
        Done[7]=6;
        Obj Slot=MakeShared<FJsonObject>();
        const bool Upper=FParse::Param(FCommandLine::Get(),TEXT("SCUpper"));
        const bool Studio=FParse::Param(FCommandLine::Get(),TEXT("SCMeeting"));
        FVector P=Upper?FVector(46.271,62.18,40.56):Start*.01;
        const double Face=Upper?0.:.1;
        List At;
        for (double NumberValue:{P.X,P.Y,P.Z,Face}) At.Add(MakeShared<FJsonValueNumber>(NumberValue));
        if (!Studio) Slot->SetArrayField(TEXT("unit_at"),At);
        Slot->SetBoolField(TEXT("v01"),false);
        ActivateStation(Slot);
        bHelp=false;
        Hint(TEXT("遥控试用  ·  回声电台的家"),TEXT("B   连入 V01    /    本次试用不改写委托进度"),6.35f);
        return;
    }
    const FString Path=JournalPath(bAuto);
    if (Path.IsEmpty()) return;
    FString File;
    Obj S;
    if (!FFileHelper::LoadFileToString(File,*Path) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(File),S) || Number(S,TEXT("version"))!=1.) return;
    const List& Q=Items(S,TEXT("progress"));
    for (int32 I=0;I<Done.Num() && I<Q.Num();++I) Done[I]=FMath::Clamp((int32)Q[I]->AsNumber(),-1,Items(Job(I),TEXT("stages")).Num());
    const List& T=Items(S,TEXT("records"));
    for (int32 I=0;I<Best.Num() && I<T.Num();++I) Best[I]=FMath::Max(0.f,(float)T[I]->AsNumber());
    for (const auto& V:Items(S,TEXT("stamps"))) if (Items(Play,TEXT("stamps")).IsValidIndex((int32)V->AsNumber())) Collected.Add((int32)V->AsNumber());
    for (const auto& V:Items(S,TEXT("met"))) if (Done.IsValidIndex((int32)V->AsNumber())) Met.Add((int32)V->AsNumber());
    Focus=(int32)Number(S,TEXT("focus"),-1);
    if (!Stage(Focus)) Focus=Current();
    Hour=FMath::Clamp((int32)Number(S,TEXT("light")),0,3);
    Climate=FMath::Clamp((int32)Number(S,TEXT("weather")),0,2);
    bSilent=Flag(S,TEXT("mute"));
    if (HasRobot()) ActivateStation(S);
    bHelp=!Flag(S,TEXT("visited"));
    UE_LOG(LogTemp,Display,TEXT("SC Read state stamps=%d focus=%d"),Collected.Num(),Focus);
}
void FSCRiver::WriteState()
{
    if (bRemoteDemo || bMidnightDemo || Chase.Active()) return;
    const FString Path=JournalPath(bAuto);
    if (Path.IsEmpty() || Done.IsEmpty()) return;
    Obj Save=MakeShared<FJsonObject>();
    auto Pack=[](const auto& DataList)
    {
        List Out;
        for (const auto& X:DataList) Out.Add(MakeShared<FJsonValueNumber>((double)X));
        return Out;
    };
    Save->SetNumberField(TEXT("version"),1);
    Save->SetArrayField(TEXT("progress"),Pack(Done));
    Save->SetArrayField(TEXT("records"),Pack(Best));
    Save->SetArrayField(TEXT("stamps"),Pack(Collected));
    Save->SetArrayField(TEXT("met"),Pack(Met));
    Save->SetNumberField(TEXT("focus"),Focus);
    Save->SetNumberField(TEXT("light"),Hour);
    Save->SetNumberField(TEXT("weather"),Climate);
    Save->SetBoolField(TEXT("mute"),bSilent);
    Save->SetBoolField(TEXT("v01"),bRobot && HasRobot());
    ArchiveStation(Save);
    Save->SetBoolField(TEXT("visited"),Age>8.f || !bHelp);
    FString Text;
    auto Writer=TJsonWriterFactory<>::Create(&Text);
    if (!FJsonSerializer::Serialize(Save.ToSharedRef(),Writer)) return;
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(Path),true);
    const FString Temp=Path+TEXT(".part");
    if (!FFileHelper::SaveStringToFile(Text,*Temp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM) ||
        !IFileManager::Get().Move(*Path,*Temp,true,false,false,true))
    {UE_LOG(LogTemp,Warning,TEXT("SC Save failed %s"),*Path);}
}
void FSCRiver::Hint(const FString& Title,const FString& Detail,float Seconds)
{
    Notice=Title;Secondary=Detail; NoticeLeft=Seconds;
}
FVector FSCRiver::PlayerFeet() const
{
    return Car?Car->GetActorLocation():Hero->Feet();
}
#include "SCLook.inl"
void FSCRiver::Controls()
{
    Pad=Control();
    auto D=[this](const FKey& Key){return PC->IsInputKeyDown(Key);};
    auto K=[this](const FKey& Key){return PC->WasInputKeyJustPressed(Key);};
    Pad.Forward=float(D(EKeys::W))-float(D(EKeys::S))+PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY);
    Pad.Right=float(D(EKeys::D))-float(D(EKeys::A))+PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
    if (Car)
    {
        Pad.Forward+=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis)-PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis);
    }
    Pad.Forward=FMath::Clamp(Pad.Forward,-1.f,1.f);
    Pad.Right=FMath::Clamp(Pad.Right,-1.f,1.f);
    PC->GetInputMouseDelta(Pad.MX,Pad.MY);
    Pad.Zoom=float(K(EKeys::MouseScrollUp))-float(K(EKeys::MouseScrollDown));
    Pad.StoryKey=K(EKeys::X)||(D(EKeys::Gamepad_LeftShoulder)&&K(EKeys::Gamepad_Special_Right));
    Pad.Rear=D(EKeys::Q)||D(EKeys::Gamepad_RightShoulder);
    Pad.Signal=D(EKeys::E)||D(EKeys::Gamepad_FaceButton_Left);
    Pad.Run=D(EKeys::LeftShift)||D(EKeys::RightShift)||D(EKeys::Gamepad_LeftThumbstick);
    Pad.Jump=K(EKeys::SpaceBar)||K(EKeys::Gamepad_FaceButton_Bottom);
    Pad.Hold=D(EKeys::SpaceBar)||D(EKeys::Gamepad_FaceButton_Bottom);
    Pad.Brake=Pad.Hold;
    Pad.Talk=K(EKeys::E)||K(EKeys::Gamepad_FaceButton_Left);
    Pad.Switch=K(EKeys::F)||K(EKeys::Gamepad_FaceButton_Top);
    Pad.Back=K(EKeys::Escape)||K(EKeys::BackSpace)||K(EKeys::Gamepad_FaceButton_Right);
    Pad.Confirm=K(EKeys::Enter)||K(EKeys::Gamepad_FaceButton_Bottom);
    Pad.Click=K(EKeys::LeftMouseButton);
    Pad.Accept=Pad.Confirm||Pad.Click;
    Pad.Settings=K(EKeys::F6)||K(EKeys::Gamepad_Special_Left);
    Pad.StickX=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX);
    Pad.StickY=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY);
    if (ViewMenu.Open)
    {
        Pad.Less=K(EKeys::Left)||K(EKeys::A)||K(EKeys::Gamepad_DPad_Left);
        Pad.More=K(EKeys::Right)||K(EKeys::D)||K(EKeys::Gamepad_DPad_Right);
        Pad.HeldDirection=int32(D(EKeys::Right)||D(EKeys::D)||D(EKeys::Gamepad_DPad_Right))-
                          int32(D(EKeys::Left)||D(EKeys::A)||D(EKeys::Gamepad_DPad_Left));
        Pad.MouseDown=D(EKeys::LeftMouseButton);
        float PX=0.f,PY=0.f;
        int32 SX=0,SY=0;
        PC->GetViewportSize(SX,SY);
        if (SX>0 && SY>0 && PC->GetMousePosition(PX,PY))
        {
            const float UIScale=FMath::Max(.25f,FMath::Min(SX/1920.f,SY/1080.f));
            Pad.Pointer=true;
            Pad.PointerX=(PX-SX*.5f)/UIScale+LookPanel::Width*.5f;
            Pad.PointerY=(PY-SY*.5f)/UIScale+LookPanel::Height*.5f;
        }
    }
    Pad.Reset=K(EKeys::R)||(ViewMenu.Open && K(EKeys::Gamepad_FaceButton_Top));Pad.Lamp=K(EKeys::L);Pad.Horn=K(EKeys::H);
    Pad.Map=K(EKeys::Tab)||K(EKeys::Gamepad_Special_Right);
    Pad.Event=K(EKeys::G);Pad.Next=K(EKeys::Q)||K(EKeys::Gamepad_RightShoulder);
    Pad.Home=K(EKeys::Home);Pad.Robot=K(EKeys::B)||(K(EKeys::Gamepad_LeftThumbstick) && D(EKeys::Gamepad_LeftShoulder));Pad.Photo=K(EKeys::P);Pad.Clock=K(EKeys::T);Pad.Storm=K(EKeys::Y);
    Pad.SeatView=K(EKeys::V)||K(EKeys::Gamepad_LeftShoulder);
    Pad.Hud=K(EKeys::F1);Pad.Music=K(EKeys::M);Pad.Recenter=K(EKeys::C)||K(EKeys::Gamepad_RightThumbstick);
    Pad.Preceding=K(EKeys::Up)||K(EKeys::W)||K(EKeys::Gamepad_DPad_Up);
    Pad.Following=K(EKeys::Down)||K(EKeys::S)||K(EKeys::Gamepad_DPad_Down);
    const FKey Keys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
    for (int32 I=0;I<9;++I) if (K(Keys[I])) Pad.Choice=I;
}
void FSCRiver::Tick(float Dt)
{
    if (!IsValid(Hero) || !IsValid(Camera)) return;
    if (!ViewMenu.Open) Age+=Dt;
    Controls();
    FilmInput(Dt);
    if (bExitAsked) return;
    if (SettingsStep()) {Pad=Control();return;}
    // Film takes supply already converted motion, while the settings QA feeds raw samples.
    if (!bAuto || bViewTest) ScaleLook(Dt);
    if (PC->GetViewTarget()!=Camera) PC->SetViewTarget(Camera);
    LineLeft-=Dt; NoticeLeft-=Dt; HandTime-=Dt; LocationTime-=Dt;
    Flash=FMath::Max(0.f,Flash-Dt*6.4f);
    Shake*=FMath::Exp(-Dt*7.8f);
    if (Pad.Hud) bHideHUD=!bHideHUD;
    if (Pad.Music)
    {
        bSilent=!bSilent;
        Hint(bSilent?TEXT("已关闭配乐"):TEXT("已开启配乐"),TEXT("M   切换"),1.65f);
        WriteState();
    }
    // Settle the initial movement component before remembering the return address.
    if (!Chase.Active() && (Pad.StoryKey || (bMidnightPending && Age>.29f && !Hero->bFallingNow)))
    {
        bMidnightPending=false;
        if (!StartMidnight()) return;
        Pad=Control();
    }
    if (Chase.Active())
    {
        NightStep(Dt);
        WalkTown(Dt); StreetFlow(Dt); SetWeather(Dt);
        if (Chase.Active()) NightView(Dt); else FrameStep(Dt);
        FilmView(Dt);
        LocalLights(Dt);WaterStep(Dt);Effects(Dt);Sound(Dt);
        bFirst=false;
        return;
    }
    FindNear();
    Overlay(Dt);
    if (bExitAsked) return;
    Portal(Dt);
    RelayStep(Dt);
    JetStep(Dt);
    Ride(Dt);
    if (!Crossing && LiftTime<0.f && PhotoTime<0.f && TrialTime<0.f) Move(Dt);
    Journey(Dt);
    EventStep(Dt);
    PhotoStep(Dt);
    WalkTown(Dt);
    StreetFlow(Dt);
    SetWeather(Dt);
    FrameStep(Dt);
    FilmView(Dt);
    LocalLights(Dt);
    WaterStep(Dt);
    Effects(Dt);
    Sound(Dt);
    bFirst=false;
}

