// Included by SCSession.cpp. Player preferences never belong to a quest slot.
FString FSCRiver::ViewPath() const
{
    if (!bAuto) return FPaths::ProjectSavedDir()/TEXT("SaveGames/Camera.json");
    if (!bViewTest) return FString();
    // Only a validated GUID can opt into sharing a disposable slot across test processes.
    FGuid TestId;
    FString Value;
    if (FParse::Value(FCommandLine::Get(),TEXT("SCViewSlot="),Value) &&
        FGuid::ParseExact(Value,EGuidFormats::Digits,TestId))
        return FPaths::ProjectSavedDir()/TEXT("Automation")/(TEXT("CheckCamera_")+TestId.ToString(EGuidFormats::Digits)+TEXT(".json"));
    static const FString Token=FGuid::NewGuid().ToString(EGuidFormats::Digits);
    return FPaths::ProjectSavedDir()/TEXT("Automation")/(TEXT("CheckCamera_")+Token+TEXT(".json"));
}
void FSCRiver::ReadSettings()
{
    Sensitivity.Reset();
    const FString Path=ViewPath();
    FString JSON;
    Obj Prefs;
    if (Path.IsEmpty() || !FFileHelper::LoadFileToString(JSON,*Path) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JSON),Prefs) ||
        Number(Prefs,TEXT("version"))!=1.) return;
    for (int32 I=0;I<LookSettings::Count;++I)
    {
        const TCHAR* Key=LookSettings::Fields[I];
        if (Prefs->HasTypedField<EJson::Number>(Key))
        {
            const double V=Number(Prefs,Key,LookSettings::Initial[I]);
            if (FMath::IsFinite(V)) Sensitivity.Set(I,float(FMath::Clamp(V,0.,1000.)));
        }
    }
}
bool FSCRiver::SaveSettings()
{
    auto& M=ViewMenu;
    if (!M.Dirty) return true;
    const FString Path=ViewPath();
    if (Path.IsEmpty()) return false;
    Obj Prefs=MakeShared<FJsonObject>();
    Prefs->SetNumberField(TEXT("version"),1);
    for (int32 I=0;I<LookSettings::Count;++I) Prefs->SetNumberField(LookSettings::Fields[I],Sensitivity.Value[I]);
    FString JSON;
    auto Writer=TJsonWriterFactory<>::Create(&JSON);
    const FString Temp=Path+TEXT(".part");
    auto& Files=IFileManager::Get();
    Files.MakeDirectory(*FPaths::GetPath(Path),true);
    const bool Saved=FJsonSerializer::Serialize(Prefs.ToSharedRef(),Writer) &&
        FFileHelper::SaveStringToFile(JSON,*Temp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM) &&
        Files.Move(*Path,*Temp,true,false,false,true);
    M.Failed=!Saved;
    M.Dirty=!Saved;
    if (!Saved) UE_LOG(LogTemp,Warning,TEXT("SC Unable to write camera preferences %s"),*Path);
    return Saved;
}
void FSCRiver::ScaleLook(float Dt)
{
    if (ViewMenu.IgnoreDelta)
    {
        // Drop warp deltas from the hand-over between visible cursor and relative capture.
        Pad.MX=Pad.MY=0.f;
        ViewMenu.IgnoreDelta=false;
    }
    const float Mouse=Sensitivity.Rate(LookSettings::Mouse);
    const float Stick=Sensitivity.Rate(LookSettings::Stick)*Dt;
    Pad.MX=Pad.MX*Mouse+Pad.StickX*Stick*735.f;
    Pad.MY=Pad.MY*Mouse+Pad.StickY*Stick*503.f;
}
void FSCRiver::OpenSettings()
{
    auto& M=ViewMenu;
    if (M.Open) return;
    M.Open=true;
    M.Hot=-1;M.Direction=0;M.Dragging=false;
    M.LastX=M.LastY=-1.f;
    M.WorldPaused=!W->IsPaused() && PC->SetPause(true);
    PC->bShowMouseCursor=true;
    FInputModeGameAndUI Mode;
    Mode.SetHideCursorDuringCapture(false);
    Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
    PC->SetInputMode(Mode);
}
void FSCRiver::CloseSettings()
{
    auto& M=ViewMenu;
    if (!SaveSettings()) Hint(TEXT("保存未完成"),TEXT("本次可用，请重试"),3.5f);
    M.Open=false;
    M.IgnoreDelta=true;
    M.Dragging=false;
    PC->bShowMouseCursor=false;
    FInputModeGameOnly Mode;
    Mode.SetConsumeCaptureMouseDown(false);
    PC->SetInputMode(Mode);
    if (M.WorldPaused) PC->SetPause(false);
    M.WorldPaused=false;
}
bool FSCRiver::SettingsStep()
{
    using L=LookSettings;
    using U=LookPanel;
    auto& M=ViewMenu;
    if (!M.Open)
    {
        const bool Leave=!Chase.Active() && Panel==Screen::Leave;
        const bool Paused=Chase.Active() && Chase.Paused;
        const bool MenuKey=(Leave || Paused) && Pad.Choice==2;
        const bool MenuChoice=Leave && Selection==2 && (Pad.Accept || Pad.Talk) && !Pad.Preceding && !Pad.Following;
        if ((!Pad.Settings && !MenuKey && !MenuChoice) || PhotoTime>=0.f) return false;
        OpenSettings();
        return true;
    }
    const double Now=FPlatformTime::Seconds();
    const float X=Pad.PointerX,Y=Pad.PointerY;
    const bool Moved=Pad.Pointer && M.LastX>=0.f && (FMath::Abs(M.LastX-X)+FMath::Abs(M.LastY-Y)>.1f);
    if (Pad.Pointer) {M.LastX=X;M.LastY=Y;}
    const int32 Under=FMath::FloorToInt((Y-U::Top)/U::Pitch);
    const bool OnRow=Pad.Pointer && X>=48 && X<=U::Width-48 && Under>=0 && Under<L::Count && Y-U::Top-Under*U::Pitch<U::RowH;
    const bool Buttons=Pad.Pointer && Y>=U::Buttons && Y<=U::Buttons+U::ButtonH;
    M.Hot=Buttons && X>=U::ResetX && X<=U::ResetX+U::ResetWidth?0:
          Buttons && X>=U::SaveX && X<=U::SaveX+U::SaveWidth?1:-1;
    if (Pad.Back || Pad.Settings || Pad.Confirm || Pad.Talk || (Pad.Click && M.Hot==1))
    {
        CloseSettings();
        return true;
    }
    const int32 Previous=M.Row;
    if (OnRow && (Moved || Pad.Click || Pad.Zoom!=0.f) && !M.Dragging) M.Row=Under;
    if (Pad.Preceding) M.Row=(M.Row+L::Count-1)%L::Count;
    if (Pad.Following) M.Row=(M.Row+1)%L::Count;
    if (Pad.Choice>=0 && Pad.Choice<L::Count) M.Row=Pad.Choice;
    if (M.Row!=Previous) {M.Direction=0;M.Dragging=false;}
    if (Pad.Click && OnRow && X>=U::Rail-12.f && X<=U::Rail+U::Length+12.f) M.Dragging=true;
    if (!Pad.MouseDown && !Pad.Click) M.Dragging=false;
    const int32 I=M.Row;
    const int32 Before=Sensitivity.Value[I];
    const bool Restore=Pad.Reset || (Pad.Click && M.Hot==0);
    if (Restore)
    {
        Sensitivity.Reset();M.Dragging=false;M.Direction=0;
    }
    else if (M.Dragging && Pad.Pointer)
    {
        Sensitivity.Set(I,L::Low[I]+FMath::Clamp((X-U::Rail)/U::Length,0.f,1.f)*(L::High[I]-L::Low[I]));
    }
    else
    {
        int32 Change=int32(Pad.More)-int32(Pad.Less);
        if (Change)
        {
            M.Direction=Change;
            M.RepeatAt=Now+.34;
        }
        else if (Pad.HeldDirection!=M.Direction) M.Direction=0;
        else if (M.Direction && Now>=M.RepeatAt)
        {
            Change=M.Direction;
            M.RepeatAt=Now+.065;
        }
        if (Pad.Zoom!=0.f) Change=Pad.Zoom>0.f?1:-1;
        if (Change) Sensitivity.Set(I,Before+L::Step*Change);
    }
    if (Restore || Sensitivity.Value[I]!=Before)
    {
        M.Dirty=true;M.Failed=false;M.SaveAt=Now+.32;
    }
    if (M.Dirty && !M.Failed && !M.Dragging && Now>=M.SaveAt) SaveSettings();
    return true;
}
