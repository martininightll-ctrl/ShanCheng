// Runtime camera tracks. Included inside FSCRiverFilm. Only loaded for explicit
// recording sessions. Never alters controls, actor transforms or game clock.
struct FReelShot
{
    double In,Out;
    FString Space;
    FVector A,B,C,D;
    float LensIn,LensOut,FStop,RollIn,RollOut;
    int32 HUD;
};
TArray<FReelShot> Reel;
int32 ReelPrevious=-1;
bool bCheckGrip=false;
void ReadReel(const FString& FileId)
{
    TArray<FString> Rows;
    const FString Path=TEXT("D:/ShanCheng/Logs/routes/")+FPaths::MakeValidFileName(FileId)+TEXT(".lens.csv");
    if(!FFileHelper::LoadFileToStringArray(Rows,*Path)){Check(false,TEXT("Lens file unavailable"));return;}
    for(const auto& Line:Rows)
    {
        TArray<FString> Parts;
        if(Line.IsEmpty() || Line.StartsWith(TEXT("#")))continue;
        if(Line.ParseIntoArray(Parts,TEXT(","),false)!=21){Check(false,TEXT("Reel field count"));continue;}
        auto Num=[&](int32 J)->double{return FCString::Atod(*Parts[J]);};
        auto Point=[&](int32 J){return FVector(Num(J),Num(J+1),Num(J+2))*100.;};
        if(Num(1)<=Num(0) || Num(15)<8. || Num(16)<8. || Num(17)<1.){Check(false,TEXT("Invalid lens row"));continue;}
        Reel.Add(FReelShot{Num(0),Num(1),Parts[2],Point(3),Point(6),Point(9),Point(12),float(Num(15)),float(Num(16)),float(Num(17)),float(Num(18)),float(Num(19)),int32(Num(20))});
    }
    UE_LOG(LogTemp,Display,TEXT("SC Lens loaded %s moves=%d"),*FileId,Reel.Num());
}
bool ReelView(FSCRiver& G)
{
    if(Reel.IsEmpty())return false;
    int32 Id=-1;
    double U=0.;
    if(Elapsed<0.)
    {
        Id=0;
        if(bVista && Elapsed < -3.8 && Reel.Num()>1)
        {
            Id=FMath::Clamp(1+FMath::FloorToInt((-Elapsed-3.8)/2.61),1,Reel.Num()-1);
            U=.406;
        }
    }
    else for(int32 K=0;K<Reel.Num();++K)
    {
        const auto& M=Reel[K];
        if(Elapsed>=M.In && Elapsed<M.Out){Id=K;U=(Elapsed-M.In)/(M.Out-M.In);break;}
    }
    if(Id<0)
    {
        if(ReelPrevious!=-1)G.bCut=true;
        ReelPrevious=-1;G.bHideHUD=!KeepHUD;
        return false;
    }
    const auto& M=Reel[Id];
    const bool Cut=ReelPrevious!=Id;
    if(Cut) UE_LOG(LogTemp,Display,TEXT("SC Lens cut %d %s t=%.4f"),Id,*M.Space,Elapsed);
    ReelPrevious=Id;
    if(bVista)Segment=Id;
    G.bHideHUD=M.HUD==0;
    if(M.Space==TEXT("play"))return false;
    if(M.Space==TEXT("game"))return true;
    // Gentle, nonzero motion through cuts. Use world space or a unit/coupe rig.
    const double W=U*(.79+.21*U*(3.-2.*U));
    FVector P=FMath::Lerp(M.A,M.B,W);
    FVector Aim=FMath::Lerp(M.C,M.D,W);
    if(M.Space==TEXT("unit") || M.Space==TEXT("face") || M.Space==TEXT("body"))
    {
        if(!G.Hero)return false;
        const FVector Origin=M.Space==TEXT("face")?G.Hero->Cornea():G.Hero->Feet();
        if(M.Space!=TEXT("unit"))
        {
            const FRotator Heading(0.,G.Hero->GetActorRotation().Yaw,0.);
            P=Heading.RotateVector(P);Aim=Heading.RotateVector(Aim);
        }
        P+=Origin;Aim+=Origin;
    }
    else if(M.Space==TEXT("tool"))
    {
        auto* Utensil=G.Sets.FindRef(TEXT("Move_Skimmer"));
        FTransform T;
        if(!Utensil || !Utensil->GetInstanceTransform(0,T,true))return false;
        P=T.TransformPosition(P);Aim=T.TransformPosition(Aim);
    }
    else if(M.Space==TEXT("coupe"))
    {
        if(G.Cars.IsEmpty() || !G.Cars[0])return false;
        FTransform Mount=G.Cars[0]->GetActorTransform();
        P=Mount.TransformPositionNoScale(P);Aim=Mount.TransformPositionNoScale(Aim);
    }
    View Eye=SCFilm::Look(P,Aim,FMath::Lerp(M.LensIn,M.LensOut,float(W)),FMath::Lerp(M.RollIn,M.RollOut,float(W)),M.FStop);
    Eye.bCut=Cut;
    if(M.Space==TEXT("coupe")) Eye.Mount=G.Cars[0];
    if(M.Space==TEXT("unit") || M.Space==TEXT("body") || M.Space==TEXT("face"))
    {
        Eye.Mount=G.Hero;
        Eye.bTranslateOnly=true;
    }
    G.SetEye(Eye);
    return true;
}
