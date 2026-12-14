#include "SCRiver.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/PostProcessVolume.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/FileHelper.h"

using namespace SCX;
namespace SCWalk
{
    static bool ExitGround(UWorld* W,ASCRider* Who,ASCDrive* Vehicle,float Side,FVector& Foot)
    {
        FCollisionQueryParams Q(SCENE_QUERY_STAT(SCExit),true,Who);
        Q.AddIgnoredActor(Vehicle);
        for (const double Offset:{0.,-65.,75.,-131.,131.})
        {
            FVector P=Vehicle->Door(Side)+Vehicle->GetActorForwardVector()*Offset;
            FHitResult Hit;
            if (!W->LineTraceSingleByChannel(Hit,P+FVector(0,0,82),P-FVector(0,0,132),ECC_Visibility,Q) ||
                Hit.ImpactNormal.Z<.72) continue;
            if (W->OverlapBlockingTestByChannel(Hit.ImpactPoint+FVector(0,0,99.),FQuat::Identity,ECC_Pawn,
                FCollisionShape::MakeCapsule(32.f,88.f),Q)) continue;
            Foot=Hit.ImpactPoint;return true;
        }
        return false;
    }
    static float RouteLength(const TArray<FVector>& Path)
    {
        float S=0.f;
        for (int32 J=1;J<Path.Num();++J) S+=FVector::Dist(Path[J-1],Path[J]);
        return S;
    }
    static FVector RoutePoint(const TArray<FVector>& Path,float S)
    {
        for (int32 J=1;J<Path.Num();++J)
        {
            const float D=FVector::Dist(Path[J-1],Path[J]);
            if (D>.04f && S<=D) return FMath::Lerp(Path[J-1],Path[J],FMath::Max(0.f,S)/D);
            S-=D;
        }
        return Path.Last();
    }
    static bool PathToDriver(UWorld* W,ASCRider* Who,ASCDrive* Vehicle,const FVector& Goal,TArray<FVector>& Path,bool Nose)
    {
        const FTransform VD=Vehicle->GetActorTransform();
        const FVector From=VD.InverseTransformPosition(Who->Feet());
        TArray<FVector> Guide;
        Guide.Add(Who->Feet());
        const double Extra=Vehicle->bUtility?31.:0.;
        if (From.Y>-92.)
        {
            // The passenger side is usually next to the pavement. Round the
            // bumper before reaching for the left hand door.
            const double Bumper=Vehicle->bUtility?244.:Nose?253.:228.;
            const double Dir=Nose?1.:-1.;
            const double Edge=Dir*(Bumper+58.);
            const double Lateral=155.+Extra;
            auto Bend=[&](double X,double Y){Guide.Add(VD.TransformPosition(FVector(X,Y,0)));};
            if (From.Y>69. && Dir*From.X<Bumper+15.)
            {
                if (Dir*From.X<Bumper-41.) Bend(Dir*(Bumper-47.),Lateral);
                Bend(Dir*(Bumper+26.),Lateral-14.);
                Bend(Edge,Lateral-68.);
            }
            Bend(Edge,-Lateral+61.);
            Bend(Dir*(Bumper+26.),-Lateral+6.);
            Bend(Dir*(Bumper-32.),-Lateral-5.);
        }
        Guide.Add(Goal);
        Path.Reset();Path.Add(Who->Feet());
        FCollisionQueryParams Params(SCENE_QUERY_STAT(SCBoard),false,Who);
        Params.AddIgnoredActor(Vehicle);
        for (int J=1;J<Guide.Num();++J)
        {
            const FVector A=Guide[J-1],B=Guide[J],C=J+1<Guide.Num()?Guide[J+1]:B;
            const double R=FMath::Min3(43.,.37*FVector::Dist2D(A,B),.37*FVector::Dist2D(C,B));
            const FVector P=B+(A-B).GetSafeNormal2D()*R,Q=B+(C-B).GetSafeNormal2D()*R;
            const FVector Start=Path.Last();
            const int Count=FMath::Max(1,FMath::CeilToInt(FVector::Dist2D(Start,P)/21.));
            for (int K=1;K<=Count+(R>.01?5:0);++K)
            {
                const float T=FMath::Clamp((K-Count)*.20f,0.f,1.f);
                FVector Point=K<=Count?FMath::Lerp(Start,P,double(K)/Count):
                    FMath::Lerp(FMath::Lerp(P,B,T),FMath::Lerp(B,Q,T),T);
                FHitResult Ground;
                if (!W->LineTraceSingleByChannel(Ground,Point+FVector(0,0,64),Point-FVector(0,0,121),ECC_Visibility,Params) ||
                    Ground.ImpactNormal.Z<.64f || FMath::Abs(Path.Last().Z-Ground.ImpactPoint.Z)>35.) return false;
                Point=Ground.ImpactPoint;
                if (W->LineTraceTestByChannel(Path.Last()+FVector(0,0,86),Point+FVector(0,0,86),ECC_Visibility,Params)) return false;
                if (FVector::Dist(Point,Path.Last())>.25) Path.Add(Point);
            }
        }
        if (Path.Num()==1) Path.Add(Goal);
        return true;
    }
    static FVector OnSeat(ASCDrive* Vehicle,ASCRider* Who)
    {
        return Vehicle->Seat()-FVector(0,0,87.5f*Who->StrideScale);
    }
}
void FSCRiver::Parking()
{
    // Only the private automated driver uses these marks. Interactive
    // sessions and timed events always follow the shipping route table.
    FString TestId;
    if (bAuto && FParse::Value(FCommandLine::Get(),TEXT("SCWheel="),TestId) &&
        (TestId==TEXT("QALoop") || TestId==TEXT("QARider") || TestId==TEXT("QATunnel")))
    {
        TArray<FString> Rows;
        const FString File=FString(TEXT("D:/ShanCheng/Logs/routes/"))+TestId+TEXT(".csv");
        if (FFileHelper::LoadFileToStringArray(Rows,*File))
        {
            SCX::Route Test;Test.Id=TestId;
            for (const auto& Row:Rows)
            {
                TArray<FString> X;Row.ParseIntoArray(X,TEXT(","),false);
                if (X.Num()!=3) continue;
                Test.Add(100.*FVector(FCString::Atod(*X[0]),FCString::Atod(*X[1]),FCString::Atod(*X[2])));
            }
            if (Test.Length>25000.f)
                RouteIds.Add(TestId,Routes.Add(MoveTemp(Test)));
        }
    }
    FActorSpawnParameters Spawn;
    Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    for (const auto& Value:Items(Play,TEXT("cars")))
    {
        const Obj Spec=Value->AsObject();
        const bool Trail=Number(Spec,TEXT("id"))>.5 || (Cars.Num()==0 && bAuto && FParse::Param(FCommandLine::Get(),TEXT("SCTrailTest")));
        FTransform T(FRotator(0,Number(Spec,TEXT("yaw")),0),Pos(Spec)+FVector(0,0,Trail?38.:24.));
        FString QA;
        if (bAuto && Cars.Num()==0 && FParse::Value(FCommandLine::Get(),TEXT("SCWheel="),QA) && RouteIds.Contains(QA))
        {
            const auto& Road=Routes[RouteIds.FindChecked(QA)];
            float StartS=348.f;
            FParse::Value(FCommandLine::Get(),TEXT("SCStartCM="),StartS);
            T=FTransform(Road.Dir(StartS).Rotation(),Road.Get(StartS)+FVector(0,0,36.));
        }
        UClass* Type=Trail?ASCTrail::StaticClass():ASCTouring::StaticClass();
        if (auto* V=W->SpawnActor<ASCDrive>(Type,T,Spawn))
        {
            Cars.Add(V);Bays.Add(T);
            UE_LOG(LogTemp,Display,TEXT("SC Vehicle %d %s bay=%s"),Cars.Num()-1,*Str(Spec,TEXT("name")),*T.GetLocation().ToString());
        }
    }
}
void FSCRiver::Mount()
{
    if (Crossing || Car || Hero->bFallingNow) return;
    if (!Cars.IsValidIndex(NextCar)) {Hint(TEXT("走到车门旁按 F"),TEXT("电梯和石拱门之间停有一辆跑车"));return;}
    ASCDrive* V=Cars[NextCar];
    if (V->GetActorUpVector().Z<.55) {V->ResetTo(Bays[NextCar]);Hint(TEXT("车已放回原位"));return;}
    Side=-1.f;
    if (!SCWalk::ExitGround(W,Hero,V,Side,TravelEnd)) {Hint(TEXT("车门旁有障碍，换一边试试"));return;}
    const bool Nose=V->GetActorTransform().InverseTransformPosition(Hero->Feet()).X>27.;
    if (!SCWalk::PathToDriver(W,Hero,V,TravelEnd,BoardingPath,Nose) &&
        !SCWalk::PathToDriver(W,Hero,V,TravelEnd,BoardingPath,!Nose))
    {Hint(TEXT("绕到车门这边"));return;}
    const float Distance=SCWalk::RouteLength(BoardingPath);
    ApproachTime=FMath::Max(.257f,Distance/FMath::Lerp(157.f,336.f,Ease((Distance-117.f)/266.f))+.08f);
    BoardingProgress=-1.f;
    Crossing=V; RideAge=0.f;bAlight=false;bSnap=false;
    TravelStart=Hero->Feet(); TravelAngle=Hero->GetActorRotation();
    Hero->bTransition=true; Hero->Ride(false,false);
    Hero->StopJumping();
    Fire(1,TEXT("unlock"),.65f);
}
void FSCRiver::Alight()
{
    if (!Car || Crossing) return;
    if (FMath::Abs(Car->SpeedKmh())>4.6f || Car->GetVelocity().Size()>173.f)
    {Hint(TEXT("先停稳再下车"),TEXT("按住空格拉手刹"));return;}
    if (Car->GetActorUpVector().Z<.55) {Hint(TEXT("按 R 将车扶正"));return;}
    Side=-1.f;
    if (!SCWalk::ExitGround(W,Hero,Car,Side,TravelEnd)) {Hint(TEXT("请挪到空旷处再下车"));return;}
    ApproachTime=0.f;BoardingProgress=1.f;
    Hero->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
    Car->Park(true);
    Crossing=Car; RideAge=0.f; bAlight=true;bSnap=false;
    TravelStart=Hero->Feet(); TravelAngle=Hero->GetActorRotation();
    Hero->bTransition=true;
    Fire(1,TEXT("unlock"),.52f);
}
void FSCRiver::Ride(float Dt)
{
    if (Crossing)
    {
        RideAge+=Dt;
        const FTransform Vehicle=Crossing->GetActorTransform();
        const float A=Vehicle.Rotator().Yaw;
        const bool Trail=Crossing->bUtility;
        const float Time=Trail?1.94f:2.32f;
        const float T=RideAge-ApproachTime;
        const float Before=BoardingProgress;
        const float Amount=FMath::Clamp(T/Time,0.f,1.f);
        const float U=bAlight?1.f-Amount:Amount;
        if (T<0.f)
        {
            const float D=SCWalk::RouteLength(BoardingPath);
            const float K=FMath::Min(.195f,.154f/ApproachTime);
            const float F=FMath::Clamp(RideAge/ApproachTime,0.f,1.f);
            const float S=(F<K?.5f*F*F/K:F>1.f-K?1.f-K-.5f*FMath::Square(1.f-F)/K:F-.5f*K)*D/(1.f-K);
            FVector P=SCWalk::RoutePoint(BoardingPath,S);
            const FVector Heading=SCWalk::RoutePoint(BoardingPath,S+45.f)-SCWalk::RoutePoint(BoardingPath,S-30.f);
            const float Face=Heading.SizeSquared2D()>25.?Heading.Rotation().Yaw:A+56.f;
            const float Approach=TravelAngle.Yaw+FMath::FindDeltaAngleDegrees((float)TravelAngle.Yaw,Face)*Ease(RideAge/.215f);
            const float Aim=Approach+FMath::FindDeltaAngleDegrees(Approach,A+56.f)*Ease((T+.261f)/.261f);
            const float Moved=FVector::Dist2D(P,Hero->Feet());
            Hero->PlaceFeet(P,Aim,false);Hero->WalkDistance+=Moved;
            Hero->MovementSpeed=FMath::Min(Moved/FMath::Max(.001f,Dt),383.f);
        }
        else
        {
            BoardingProgress=U;
            auto Between=[&](float Begin,float End){return Ease((U-Begin)/(End-Begin));};
            const float Swing=Between(.093f,.351f)*(1.f-Between(.787f,.981f));
            Crossing->OpenDoor(Swing);
            const float Step=Between(.282f,.529f),WaistTurn=Between(.26f,.551f),Lower=Between(.405f,.696f);
            const float Inside=Between(.532f,.785f);
            const float BackOff=Between(.091f,.267f)*(1.f-Between(.279f,.443f));
            const FVector Doorway=Vehicle.InverseTransformPosition(TravelEnd);
            const FVector Sit=Vehicle.InverseTransformPosition(SCWalk::OnSeat(Crossing,Hero));
            const FVector Landing(Trail?-25.:-47.,Trail?-128.:-122.,Doorway.Z+(Trail?21.:-3.));
            FVector Rel=FMath::Lerp(Doorway,Landing,Step)+FVector(-13,-14,-3.)*BackOff;
            Rel.X=FMath::Lerp(Rel.X,Sit.X,Between(.439f,.701f));
            Rel.Y=FMath::Lerp(Rel.Y,Sit.Y,Between(.452f,.782f));
            Rel.Z=FMath::Lerp(Rel.Z,Sit.Z,Lower);
            const float Face=A+56.f-72.f*WaistTurn+16.f*Inside;
            Hero->PlaceFeet(Vehicle.TransformPosition(Rel),Face,false);
            Hero->MovementSpeed=0.f;Hero->Reach=0.f;Hero->SlideSeat=U;
            Hero->SitAmount=Between(.456f,.758f);
            Hero->bSportRim=true;
            Hero->CarSteering=Crossing->SteeringRack;
            Hero->GraspWeight=Trail?0.f:
                Between(0.f,.102f)*(1.f-Between(.225f,.343f))+Between(.681f,.784f)*(1.f-Between(.947f,1.f));
            Hero->DoorHandle=Crossing->Pull(U>.46f);
            Hero->PlantedToe=Vehicle.TransformPosition(Doorway+FVector(-2,-12,8.13));
            if ((!bAlight && Before<.974f && U>=.974f) || (bAlight && Before>.088f && U<=.088f))
                Fire(1,TEXT("latch"),.83f);
        }
        if (T>=Time)
        {
            Crossing->OpenDoor(0.f);
            Hero->Reach=0.f;Hero->SlideSeat=-1.f;Hero->GraspWeight=0.f;
            Hero->bTransition=false;BoardingProgress=-1.f;
            if (!bAlight)
            {
                Car=Crossing;Hero->Ride(true,false);Hero->SitAmount=1.f;
                Hero->PlaceFeet(SCWalk::OnSeat(Car,Hero),A,false);
                PC->Possess(Car);
                Car->Park(false);bLamp=Night>.26f || Rain>.21f;
                Car->Light(bLamp);Yaw=A;Pitch=-9.f;Zoom=1.f;
                DriveAge=0.f;CarTurn=0.f;
                if (!bAuto) Hint(TEXT("W S   油门与倒车     A D   转向"),TEXT("空格   手刹      F   下车      G   计时"),4.3f);
                UE_LOG(LogTemp,Display,TEXT("SC Entered Chaos car=%d location=%s"),Cars.Find(Car),*Car->GetActorLocation().ToString());
            }
            else
            {
                PC->Possess(Hero);
                Hero->Ride(false,false);Hero->SitAmount=0.f;
                Hero->PlaceFeet(TravelEnd,A+56.f);
                Yaw=A+33.f;Pitch=-10.f;Car=nullptr;
                UE_LOG(LogTemp,Display,TEXT("SC Disembark on foot %s"),*Hero->Feet().ToString());
            }
            PC->SetViewTarget(Camera);
            Crossing=nullptr;
        }
    }
    if (Car && !Crossing)
    {
        // A riding pawn must inherit the *same* Chaos interpolation as the cabin.
        // Copying only pre-physics X/Y every tick leaves a full frame of drift.
        if (Hero->GetAttachParentActor()!=Car)
        {
            if (Hero->AttachToActor(Car,FAttachmentTransformRules::SnapToTargetNotIncludingScale))
            {
                const FVector Seat=Car->GetActorTransform().InverseTransformPosition(Car->Seat());
                const float Lift=Hero->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+1.85f-87.5f*Hero->StrideScale;
                Hero->GetCapsuleComponent()->SetRelativeLocationAndRotation(Seat+FVector(0,0,Lift),FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);
            }
            else Hero->PlaceFeet(SCWalk::OnSeat(Car,Hero),Car->GetActorRotation().Yaw,false);
        }
        Hero->bSportRim=true;
        Hero->CarSteering=Car->SteeringRack;
        DriveAge+=Dt;
        if (Car->TouchTime>LastImpact && Car->ImpactSpeed>0.f)
        {
            LastImpact=Car->TouchTime;
            Shake=FMath::Min(1.3f,Car->ImpactSpeed*.00135f);
            Fire(3,TEXT("impact"),.44f+Shake*.39f,RNG.FRandRange(.86f,1.15f));
        }
    }
}
void FSCRiver::Rescue()
{
    if (Crossing) return;
    if (Car)
    {
        float Near=MAX_flt,Along=0.f;int32 Chosen=-1;
        for (int32 I=0;I<Routes.Num();++I)
        {
            const auto& R=Routes[I]; if (R.bFoot || R.Length<=500.f) continue;
            float D=MAX_flt;float S=R.Closest(Car->GetActorLocation(),D);
            if (D<Near) {Near=D;Chosen=I;Along=S;}
        }
        const int32 Index=Cars.Find(Car);
        if (!Bays.IsValidIndex(Index)) return;
        FTransform T=Bays[Index];
        if (Near<1800.f*1800.f && Routes.IsValidIndex(Chosen))
        {
            const auto& R=Routes[Chosen];
            T=FTransform(R.Dir(Along).Rotation(),R.Get(Along)+FVector(0,0,44.));
        }
        Car->ResetTo(T);Car->Park(false);Car->Light(bLamp);
        Yaw=T.Rotator().Yaw; CarTurn=0.f; Pitch=-9.f;
        if (Challenge>=0) {Gate=0;Watch=-1.f;}
        Hint(TEXT("车辆已扶正"),TEXT("计时须从起点重新开始"));
    }
    else
    {
        Hero->PlaceFeet(Start,27.f);Yaw=26.f;Pitch=-8.f;
        Hint(TEXT("已回到洪崖洞入口"));
    }
    Stall=0.f;bCut=true;
}
void FSCRiver::Move(float Dt)
{
    const bool Active=Panel==Screen::World;
    if (Panel==Screen::Talk && Receiver==Talker && Folks.IsValidIndex(Talker) &&
        Transfer==0.f && !Car && ApproachTimeLeft>0.f)
    {
        const auto Gap=Folks[Talker].P-Hero->Feet();
        float Distance=Gap.Size2D();
        ApproachTimeLeft-=Dt;
        if (Distance>(Talker==0?104.f:102.f) && ApproachTimeLeft>0.f)
        {
            Hero->WalkInput(Gap.GetSafeNormal2D(),false,FMath::Clamp((Distance-86.f)/62.f,.24f,.91f));
            return;
        }
        ApproachTimeLeft=0.f;
    }
    if (bGettingParcel)
    {
        PickupWait+=Dt;
        const FVector Approach=ParcelHome-Hero->Feet();
        if (!Active || Car || Crossing || PickupWait>2.91f || Pad.Jump)
        {
            bGettingParcel=false;
        }
        else if (Approach.Size2D()>65.)
        {
            Hero->WalkInput(Approach.GetSafeNormal2D(),false,FMath::Clamp(float((Approach.Size2D()-50.)/48.),.46f,1.f));
            return;
        }
        else
        {
            bGettingParcel=false;
            Advance(0);
        }
    }
    if (Active && !Car && LeanIn>=0.f && LeanIn<1.032f)
    {
        Hero->WalkInput(FVector::ZeroVector,false,0.f);
        const float Angle=float((ParcelHome-Hero->Feet()).Rotation().Yaw);
        Hero->SetActorRotation(FRotator(0.,FMath::FixedTurn((float)Hero->GetActorRotation().Yaw,Angle-19.f,Dt*432.f),0.));
        return;
    }
    if (Car)
    {
        const float TargetSteer=Active?Pad.Right:0.f;
        CarTurn=FMath::FInterpTo(CarTurn,TargetSteer,Dt,FMath::Abs(TargetSteer)<.001f?9.2f:5.87f);
        Car->Input(Active?Pad.Forward:0.f,CarTurn,!Active || Pad.Brake);
        if (Active && Pad.Lamp) {bLamp=!bLamp;Car->Light(bLamp);}
        if (Active && Pad.Horn) Fire(1,TEXT("horn"),.73f,Car->bUtility?.88f:1.04f);
        if (Car->GetActorUpVector().Z<.22f) Stall+=Dt;
        else Stall=0.f;
        if (Stall>3.f && Stall<3.1f) Hint(TEXT("R   将车辆扶正"));
    }
    else if (Active)
    {
        const FVector Forward=FRotator(0,Yaw,0).Vector();
        const FVector Right=FVector::CrossProduct(FVector::UpVector,Forward);
        FVector Direction=Pad.Forward*Forward+Pad.Right*Right;
        // The city walkers yield to the player's projected route. Leave enough
        // passing distance even if the player starts a sprint from rest.
        const float Power=FMath::Min(1.f,float(Direction.Size2D()));
        if (Power>.08f && !Hero->bFallingNow)
        {
            const FVector Here=Hero->Feet(),D=Direction.GetSafeNormal2D();
            const FVector Across(-D.Y,D.X,0.);
            const float Rate=Pad.Run?497.f:166.f;
            const double Speed=FMath::Lerp(double(Rate),FMath::Min(double(Rate),Hero->GetVelocity().Size2D()),.32);
            double Along=10000.,Desired=0.,Scale=1.;
            int32 Nearest=INDEX_NONE;
            for (int32 J=0;J<Folks.Num();++J)
            {
                auto& N=Folks[J];
                FVector Gap=N.P-Here;
                if (!N.Pawn || FMath::Abs(Gap.Z)>100. || Gap.SizeSquared2D()>428.*428.) continue;
                Gap.Z=0.;
                const double Projection=FVector::DotProduct(D,Gap);
                if (Projection<1.) continue;
                const double V=FVector::DotProduct(Across,Gap);
                const FVector Velocity=FRotator(0,N.Facing,0).Vector()*N.Speed;
                const double Approach=Speed-FVector::DotProduct(D,Velocity);
                if (Approach<19.) continue;
                const double T=Projection/Approach;
                const double Lateral=V+FVector::DotProduct(Across,Velocity)*FMath::Clamp(T,0.,.64);
                const double Space=N.CanopyRadius>.01f?91.:76.;
                if (N.bStory || (!Pad.Run && !Routes.IsValidIndex(N.Track)))
                {
                    // Give the player room to stop in front of an interaction.
                    if (FMath::Abs(V)<52.)
                        Scale=FMath::Min(Scale,double(Ease((Gap.Size2D()-51.)/(Pad.Run?142.:46.))));
                    continue;
                }
                if (T>.95 || FMath::Abs(Lateral)>Space+9. || Projection>Along) continue;
                // Commit to the passing side. Use current clearance near contact.
                const double Clearance=FMath::Lerp(V,Lateral,double(Ease((Projection-72.)/137.)));
                const double PassingSide=J==Passing && FMath::Abs(PassBias)>.045f && FMath::Abs(Clearance)<43. ?
                    FMath::Sign(PassBias):(Clearance>0.?-1.:1.);
                const double Needed=Space+PassingSide*Clearance;
                Desired=PassingSide*FMath::Clamp(Needed/FMath::Max(99.,Projection)*1.54,0.,.79)*Ease((.95-T)*2.94);
                // Steer tangent to the capsule until our shoulders clear.
                if (Projection<108. && FMath::Abs(V)<54. && Gap.SizeSquared2D()<109.*109.)
                {
                    const double Reach=Ease((109.-Gap.Size2D())/43.)*Ease((57.-FMath::Abs(V))/37.);
                    Desired=PassingSide*FMath::Max(FMath::Abs(Desired),2.63*Reach);
                }
                if (FMath::Abs(V)<47. && Projection<96.)
                    Scale=FMath::Min(Scale,.31+.69*Ease((Projection-36.)/60.));
                Along=Projection;Nearest=J;
            }
            Passing=Nearest;
            PassBias=FMath::Lerp(PassBias,float(Desired),Blend(Dt,Desired==0.?13.4f:17.2f));
            Direction=(D+Across*PassBias).GetSafeNormal2D()*Scale*Power;
        }
        else {Passing=INDEX_NONE;PassBias=0.f;}
        Hero->WalkInput(Direction,Pad.Run,(float)Direction.Size());
        if (!bRobot && Pad.Jump && Hero->CanJump()) Hero->Jump();
        if (!Pad.Hold && !Pad.Jump) Hero->StopJumping();
    }
    const FVector P=PlayerFeet();
    if (P.Z<-2650. || P.X>49200. || P.X<-41500. || P.Y>30400. || P.Y<-15100.) Rescue();
    for (int32 I=0;I<Cars.Num();++I)
    {
        auto* V=Cars[I];if (V!=Car && V->GetActorLocation().Z<-1800.) V->ResetTo(Bays[I]);
    }
}
void FSCRiver::SyncView()
{
    auto* Anchor=LateMount.Get();
    if (!Anchor || !IsValid(Camera)) return;
    const FTransform Now=Anchor->GetActorTransform();
    const FVector Delta=Now.GetLocation()-BeforePhysics.GetLocation();
    if (Frame.bTranslateOnly)
    {
        Frame.P+=Delta;
    }
    else
    {
        const FQuat DeltaR=Now.GetRotation()*BeforePhysics.GetRotation().Inverse();
        Frame.P=Now.TransformPositionNoScale(BeforePhysics.InverseTransformPositionNoScale(Frame.P));
        Frame.R=(DeltaR*Frame.R.Quaternion()).Rotator();
    }
    Camera->SetActorLocationAndRotation(Frame.P,Frame.R,false,nullptr,ETeleportType::TeleportPhysics);
    BeforePhysics=Now;
}
void FSCRiver::SetEye(const View& V)
{
    Frame=V;
    LateMount=V.Mount;
    if (V.Mount) BeforePhysics=V.Mount->GetActorTransform();
    auto* Lens=Camera->GetCameraComponent();
    Lens->SetFieldOfView(V.Fov);
    auto& FXSettings=Lens->PostProcessSettings;
    // Exposure compensation for a long lens metering across the unlit river.
    // Use continuous distance and focus, so transitions are also valid in photo mode.
    if (Grade)
    {
        const float OverWater=Ease((-float(V.P.Y)-4900.f)/21100.f)*Ease((V.Focus-9100.f)/18500.f);
        FXSettings.bOverride_AutoExposureBias=true;
        FXSettings.AutoExposureBias=Grade->Settings.AutoExposureBias+1.23f*Night*OverWater;
        FXSettings.bOverride_ColorGain=true;
        FXSettings.ColorGain=FVector4(1.+.026*Night,1.,1.-.048*Night-.067*OverWater*Night,1.);
        FXSettings.bOverride_VignetteIntensity=true;
        FXSettings.VignetteIntensity=.22f-.062f*OverWater;
        // For the audio postcard only. Return the camera to the global
        // volume's saturation as soon as this one cut ends.
        const bool Future=Chase.Phase==SCNight::Beat::Call && Chase.VO==2;
        FXSettings.bOverride_ColorSaturation=Future;
        if (Future)
        {
            FXSettings.ColorSaturation=FVector4(1.,1.,1.,.144);
            FXSettings.ColorGain=FVector4(.51,.765,.889,.79);
            FXSettings.AutoExposureBias-=2.02f;
            FXSettings.VignetteIntensity=.474f;
        }
    }
    FXSettings.bOverride_DepthOfFieldFocalDistance=true;
    FXSettings.DepthOfFieldFocalDistance=FMath::Max(V.Focus,63.f);
    FXSettings.bOverride_DepthOfFieldFstop=true;
    FXSettings.DepthOfFieldFstop=V.Aperture;
    FXSettings.bOverride_DepthOfFieldSensorWidth=true;
    FXSettings.DepthOfFieldSensorWidth=34.7f;
    Lens->PostProcessBlendWeight=1.f;
    Camera->SetActorLocationAndRotation(V.P,V.R,false,nullptr,ETeleportType::TeleportPhysics);
    if (V.bCut && PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
}
void FSCRiver::FrameStep(float Dt)
{
    bool Reset=bCut || bFirst;bCut=false;
    static const bool TestCab=FParse::Param(FCommandLine::Get(),TEXT("SCSeatCam"));
    if (Car && !Crossing && Panel==Screen::World && Pad.SeatView)
    {
        bSeatView=!bSeatView;
        CabYaw=CabPitch=CabDelay=CabZoom=0.f;
    }
    const bool Inside=Car && (bSeatView || (bAuto && TestCab)) && !Crossing && Panel!=Screen::Photo;
    if (bInCab!=Inside)
    {
        bInCab=Inside;Reset=true;
        // Hide only the driver's head during a seated, first-person view.
        // The body, arms, fingers, controls and door still use the same pose.
        if (Inside) Hero->GetMesh()->HideBoneByName(TEXT("neck_01"),PBO_None);
        else Hero->GetMesh()->UnHideBoneByName(TEXT("neck_01"));
        for (auto* V:Cars) if (auto* Coupe=Cast<ASCTouring>(V)) Coupe->bDrivingPOV=Inside && V==Car;
        if (!Inside && Car) {Yaw=Car->GetActorRotation().Yaw;Pitch=-9.7f;Zoom=1.f;RecenterTime=0.f;}
        CabYaw=CabPitch=CabZoom=CabDelay=0.f;
    }
    if (TrialTime>=0.f && Folks.IsValidIndex(CookIndex) && Folks[CookIndex].Pawn)
    {
        // Render the real animated workbench from the strap mount; constrain
        // the lens down toward the pot. This never accesses a physical camera.
        const auto& Vendor=Folks[CookIndex];
        const FTransform Head=Vendor.Pawn->GetMesh()->GetSocketTransform(TEXT("head"));
        const FQuat Axes=FRotationMatrix::MakeFromXZ(Head.GetUnitAxis(EAxis::Y),Head.GetUnitAxis(EAxis::X)).ToQuat();
        const FVector Origin=Head.GetLocation()+Axes.RotateVector(FVector(17.13,.71,10.74)*Vendor.Scale);
        const FVector Pot=Pos(Vendor.Info,TEXT("workbench"))+FVector(103.31,17.48,119.03);
        View Test;
        Test.P=Origin;
        Test.R=(Pot-Test.P).Rotation();
        Test.R.Roll=.36f*FMath::Sin(TrialTime*1.61f);
        Test.Focus=FVector::Dist(Pot,Test.P);Test.Aperture=8.f;
        Test.Fov=101.4f;Test.bCut=Reset;
        SetEye(Test);return;
    }
    if (Panel==Screen::Photo && PhotoTime<0.f)
    {
        Snapshot.R.Yaw+=Pad.MX*.115;
        Snapshot.R.Pitch=FMath::Clamp(Snapshot.R.Pitch+Pad.MY*.109,-85.,85.);
        Snapshot.Fov=FMath::Clamp(Snapshot.Fov-4.f*Pad.Zoom,17.f,95.f);
        const FVector Delta=Snapshot.R.Vector()*Pad.Forward+FRotationMatrix(Snapshot.R).GetUnitAxis(EAxis::Y)*Pad.Right+
            FVector::UpVector*(float(PC->IsInputKeyDown(EKeys::SpaceBar))-float(PC->IsInputKeyDown(EKeys::LeftControl)));
        const FVector Anchor=PlayerFeet()+FVector(0,0,149);
        const FVector Next=Anchor+(Snapshot.P+Delta*Dt*(Pad.Run?680.f:165.f)*Sensitivity.Rate(LookSettings::Photo)-Anchor).GetClampedToMaxSize(2380.);
        FCollisionQueryParams Q(SCENE_QUERY_STAT(SCPhotoCamera),false,Hero);
        if (Car) Q.AddIgnoredActor(Car);
        FHitResult H;
        if (W->SweepSingleByChannel(H,Snapshot.P,Next,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(9.f),Q))
            Snapshot.P=H.Location+H.Normal*3.;
        else Snapshot.P=Next;
        if (W->LineTraceSingleByChannel(H,Snapshot.P,Snapshot.P+Snapshot.R.Vector()*50000.,ECC_Visibility,Q))
            Snapshot.Focus=FMath::FInterpTo(Snapshot.Focus,H.Distance,Dt,6.f);
        else Snapshot.Focus=28500.f;
        Snapshot.Aperture=FMath::Clamp(Focal,1.6f,12.f);
    }
    if (PhotoTime>=0.f || Panel==Screen::Photo)
    {
        Snapshot.bCut=PhotoTime>=0.f && PhotoTime<=Dt*1.01f;
        SetEye(Snapshot);return;
    }
    const float Speed=Car?FMath::Abs(Car->SpeedKmh()):0.f;
    const float ReturnRate=Sensitivity.Rate(LookSettings::Center);
    if (bInCab && Car)
    {
        if (Panel==Screen::World)
        {
            CabDelay-=Dt;
            if (FMath::Abs(Pad.MX)+FMath::Abs(Pad.MY)>.07f)
            {
                CabYaw=FMath::Clamp(CabYaw+Pad.MX*.135f,-93.f,93.f);
                CabPitch=FMath::Clamp(CabPitch+Pad.MY*.124f,-41.f,17.f);
                CabDelay=1.38f;
            }
            if (Pad.Recenter) CabYaw=CabPitch=CabZoom=CabDelay=0.f;
            if (Speed>3.f && CabDelay<0.f)
            {
                CabYaw=FMath::FInterpTo(CabYaw,0.f,Dt,5.6f*ReturnRate);
                CabPitch=FMath::FInterpTo(CabPitch,0.f,Dt,5.6f*ReturnRate);
            }
            CabZoom=FMath::Clamp(CabZoom-Pad.Zoom*3.8f,-17.4f,9.f);
        }
        const FTransform Cab=Car->GetActorTransform();
        const FVector Driver=Cab.TransformPosition(Car->bUtility?FVector(11.7,-38.8,144.0):FVector(-21.6,-36.2,93.7));
        FRotator Look=Cab.Rotator();
        Look.Pitch=Look.Pitch*.88-8.08+CabPitch;
        Look.Roll=Look.Roll*.76+FMath::Sin((double)Age*51.)*(double)Shake*.58;
        Look.Yaw+=CabYaw+FMath::Clamp(CarTurn*Speed*.078f,-4.11f,4.11f);
        Yaw=Look.Yaw;
        FollowView={Driver,Look,94.6f+CabZoom,863.f,15.f,Reset,Car,false};
        SetEye(FollowView);return;
    }
    if (Panel==Screen::World && !Crossing)
    {
        RecenterTime-=Dt;
        if (FMath::Abs(Pad.MX)+FMath::Abs(Pad.MY)>.017f)
        {
            Yaw=FRotator::NormalizeAxis(Yaw+Pad.MX*(Car?.143f:.165f));
            Pitch=FMath::Clamp(Pitch+Pad.MY*.147f,Car?-48.f:-57.f,Car?24.f:63.f);
            RecenterTime=Car?1.58f:.61f;
        }
        Zoom=FMath::Clamp(Zoom-Pad.Zoom*.124f,.54f,1.51f);
        if (Pad.Recenter) {Yaw=(Car?Car->GetActorRotation():Hero->GetActorRotation()).Yaw; Pitch=-10.f;Zoom=1.f;RecenterTime=0.f;}
        if (Car && RecenterTime<=0.f && Speed>2.f)
        {
            const auto Vel=Car->GetVelocity();
            const float Nose=Car->GetActorRotation().Yaw;
            float Goal=Nose+FMath::Clamp(FMath::FindDeltaAngleDegrees(Nose,(float)Vel.Rotation().Yaw),-16.f,16.f)*.21f;
            if (Car->SpeedKmh()<-1.f) Goal=Nose;
            Yaw=FRotator::NormalizeAxis(Yaw+FMath::FindDeltaAngleDegrees(Yaw,Goal)*Blend(Dt,5.8f*ReturnRate));
            Pitch=FMath::FInterpTo(Pitch,-9.7f+FMath::Min(Speed*.018f,2.2f),Dt,2.61f*ReturnRate);
        }
    }
    const bool Hover=bRobot && !Car && (JetTimer>0.f || bJetFall);
    JetView=FMath::Lerp(JetView,Hover?1.f:0.f,Blend(Dt,Hover?7.6f:4.03f));
    const float RunAlpha=FMath::Clamp((Hero->MovementSpeed-170.f)/322.f,0.f,1.f);
    FVector Pivot=Car?Car->GetActorLocation()+FVector(0,0,Car->bUtility?147.:113.):Hero->Feet()+FVector(0,0,151.0);
    FRotator Eye(Pitch,Yaw,0);
    float Dist=Car?(617.f+FMath::Min(Speed*1.45f,190.f)):304.f+RunAlpha*27.f;
    float Width=Car?0.f:51.f;
    float Fov=Car?65.f+FMath::Min(Speed*.085f,11.f):63.5f+RunAlpha*4.6f;
    float Aperture=Car?6.2f:4.81f;
    bool Talk=Panel==Screen::Talk && Folks.IsValidIndex(Talker);
    if (Talk)
    {
        const auto& N=Folks[Talker];
        FVector Target=N.P+FVector(0,0,149.*N.Scale);
        const FVector Me=Hero->Feet()+FVector(0,0,151);
        const FVector Dir=(Target-Me).GetSafeNormal2D();
        const FVector SideAxis=FVector::CrossProduct(FVector::UpVector,Dir);
        const float Length=FVector::Dist2D(Me,Target);
        Pivot=Target-SideAxis*13.+FVector(0,0,-6);
        Dist=FMath::Clamp(Length+58.f,191.f,326.f);
        Width=0.f;Fov=47.f;Aperture=2.71f;
        const bool Exchange=Talker==Receiver && Transfer>=0.f;
        const float Arc=Exchange?1.f-Ease((Transfer-(FirstItem==1?4.97f:1.75f))/.72f):0.f;
        // Frame both wrists and the parcel for the hand-off, then settle on the speaker.
        const FVector Desired=Target-Dir*(Dist-Arc*42.f)+SideAxis*(65.+.105*Length+Arc*138.)+FVector(0,0,5.-9.*Arc);
        Pivot-=Arc*(Dir*42.+FVector(0.,0.,19.));
        Fov+=Arc*9.5f;
        Aperture+=Arc*2.1f;
        Eye=(Pivot-Desired).Rotation();Dist=FVector::Dist(Pivot,Desired);
    }
    else if (Crossing)
    {
        const float Tr=BoardingProgress<0.f?Ease((RideAge-ApproachTime+.763f)/.763f):1.f;
        const float SeatBlend=BoardingProgress<0.f?0.f:Ease((BoardingProgress-.744f)/.256f);
        const auto Pose=Crossing->GetActorTransform();
        FVector Centre=Pose.TransformPosition(FVector(-33,-111,Crossing->bUtility?105.:74.));
        Centre=FMath::Lerp(Centre,Pose.TransformPosition(FVector(0.,0.,Crossing->bUtility?147.:113.)),SeatBlend);
        Pivot=FMath::Lerp(Pivot,Centre,Tr);
        const float Delta=FMath::FindDeltaAngleDegrees(Yaw,float(Crossing->GetActorRotation().Yaw)+54.f*(1.f-SeatBlend));
        Eye=FRotator(FMath::Lerp(Pitch,-10.f,Tr),Yaw+Delta*Tr,0.);
        Fov=FMath::Lerp(Fov,56.f+9.f*SeatBlend,Tr);
        Width=FMath::Lerp(Width,0.f,Tr);
        Dist=FMath::Lerp(Dist,427.f+190.f*SeatBlend,Tr);
    }
    else
    {
        if (!Car && bRobot)
        {
            const float V=JetView;
            // Frame the boots and the counterpulse. Keep the near plane clear
            // above steps and let the same camera obstruction test shorten the arm.
            Dist=FMath::Lerp(Dist+28.f,491.f,V);
            Width=FMath::Lerp(Width,32.f,V);
            Fov=FMath::Lerp(Fov,70.6f,V);
            Pivot.Z-=32.f+55.f*V;
            Eye.Pitch=FMath::Clamp(Eye.Pitch-4.25f*V,-66.f,49.f);
            Aperture=FMath::Lerp(Aperture,6.32f,V);
        }
        Dist*=Zoom;
        const float Flight=FMath::Abs(Hero->StairPitch);
        if (!Car && Flight>.001f)
        {
            Width=FMath::Lerp(Width,17.f,Flight);
            Dist=FMath::Lerp(Dist,FMath::Min(Dist,258.f),Flight);
            Fov+=Flight*14.3f;
            Eye.Pitch=FMath::Clamp(Eye.Pitch+Hero->StairPitch*(Hero->StairPitch>0?9.7f:18.6f),-63.,43.);
            Pivot.Z-=15.9f*Flight;
            Aperture=FMath::Lerp(Aperture,6.1f,Flight);
        }
        // On narrow half-landings keep the camera on the inner side of the lamp brackets.
        const FVector Feet=Hero->Feet();
        if (!Car && Feet.X>13129. && Feet.X<14049. && Feet.Y>9. && Feet.Y<712. && Feet.Z<1289.)
        {
            Width=FMath::Min(20.f,Width);Dist=FMath::Min(FMath::Lerp(199.f,262.f,Flight),Dist);
            Fov=FMath::Max(74.f,Fov);
        }
    }
    // Carry the shoulder camera just under a passing canopy. The actor's
    // hand drives both this oriented bound and the visible umbrella.
    float Adjust=0.f;
    if (!Car && !Crossing && Eye.Pitch<-.01 && Eye.Pitch>-34. && Rain>.19f)
    {
        const FVector Sight=-Eye.Vector()*Dist+FRotationMatrix(Eye).GetUnitAxis(EAxis::Y)*Width;
        for (const auto& N:Folks)
        {
            if (!N.Pawn || N.CanopyRadius<=0.f || !N.bWasSheltered) continue;
            const FVector V=N.RainCentre-Pivot;
            const double U=FVector::DotProduct(V,Sight)/FMath::Max(Sight.SizeSquared(),1.);
            if (U<.09 || U>1.53) continue;
            const FVector Near=V-Sight*FMath::Min(1.,U);
            const double H=FVector::DotProduct(Near,N.RainNormal);
            const double Edge=(Near-N.RainNormal*H).Size()-N.CanopyRadius;
            if (Edge>65. || H>111. || H<-123.) continue;
            const float Weight=Ease((65.-Edge)/66.)*Ease((99.-FMath::Abs(H))/55.);
            Adjust=FMath::Max(Adjust,float(FMath::Clamp(-1.4-Eye.Pitch,0.,13.7))*Weight);
        }
    }
    CanopyPitch=Reset ? Adjust:FMath::Lerp(CanopyPitch,Adjust,Blend(Dt,Adjust>CanopyPitch?11.2f:4.69f));
    Eye.Pitch+=CanopyPitch;
    if (!Reset)
    {
        // Timed dialogue and entry shots retain their original framing.
        const float Tracking=(Panel==Screen::World && !Crossing)?Sensitivity.Rate(LookSettings::Follow):1.f;
        const float K=Blend(Dt,Tracking*(Talk?6.35f:Car?19.f:Hover?18.6f:14.f));
        FVector Smooth=FMath::Lerp(AimPivot,Pivot,K);
        Smooth.Z=FMath::Lerp(AimPivot.Z,Pivot.Z,Blend(Dt,Tracking*(Talk?6.7f:Car?10.6f:Hover?18.5f:Hero->bFallingNow?9.f:11.4f)));
        Pivot=Smooth;
        Eye=FMath::RInterpTo(FollowView.R,Eye,Dt,Tracking*(Talk?6.25f:Car?12.5f:22.f));
        Fov=FMath::FInterpTo(FollowView.Fov,Fov,Dt,5.9f);
    }
    AimPivot=Pivot;
    const FVector SideVector=FRotationMatrix(Eye).GetUnitAxis(EAxis::Y);
    const FVector Arm=-Eye.Vector()*Dist+SideVector*Width;
    FCollisionQueryParams Ignore(SCENE_QUERY_STAT(SCShoulder),false,Hero);
    if (Car) Ignore.AddIgnoredActor(Car);
    if (Crossing) Ignore.AddIgnoredActor(Crossing);
    if (Talk && Folks[Talker].Pawn) Ignore.AddIgnoredActor(Folks[Talker].Pawn);
    FHitResult Hit;
    float Clear=Arm.Size();
    if (W->SweepSingleByChannel(Hit,Pivot,Pivot+Arm,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(Car?19.f:13.f),Ignore))
        Clear=FMath::Max(11.f,Hit.Distance-4.f);
    float CrowdClear=Clear;
    if (!Car && !Crossing)
    {
        const FVector Axis=Arm.GetSafeNormal();
        for (const auto& N:Folks)
        {
            if (!N.Pawn || (Talk && N.Pawn==Folks[Talker].Pawn)) continue;
            const FVector Head=N.P+FVector(0.,0.,151.*N.Scale)-Pivot;
            const double U=FVector::DotProduct(Head,Axis);
            if (U<92. || U>Clear+92.) continue;
            const FVector Offset=Head-Axis*U;
            if (Offset.Z<-60. || Offset.Z>158.) continue;
            const double Weight=Ease((67.-Offset.Size2D())/41.)*Ease((Offset.Z+60.)/35.)*Ease((Clear+92.-U)/75.);
            CrowdClear=FMath::Min(CrowdClear,FMath::Lerp(Clear,FMath::Clamp(float(U)-56.f,88.f,FMath::Max(88.f,Clear)),float(Weight)));
        }
    }
    if (Reset) ArmLength=CrowdClear;
    else if (CrowdClear<ArmLength) ArmLength=FMath::Min(Clear,FMath::Lerp(ArmLength,CrowdClear,Blend(Dt,18.3f)));
    else ArmLength=FMath::Min(ArmLength,Clear);
    if (CrowdClear>ArmLength) ArmLength=FMath::FInterpTo(ArmLength,CrowdClear,Dt,Talk?6.9f:8.3f);
    FVector Location=Pivot+Arm.GetSafeNormal()*ArmLength;
    if (Shake>.01f)
    {
        Location+=FVector(0,FMath::Sin(Age*61.f)*Shake*3.75,FMath::Sin(Age*137.f)*Shake*3.25);
        Eye.Roll=FMath::Sin(Age*48.f)*Shake*1.6;
    }
    if (Car) Eye.Roll-=CarTurn*FMath::Min(1.14f,Speed*.021f);
    const float FocusDistance=Talk && Folks[Talker].Pawn ?
        FVector::DotProduct(Folks[Talker].Pawn->Cornea()-Location,Eye.Vector()):ArmLength+(Car?120.f:69.f);
    FollowView={Location,Eye,Fov,FocusDistance,Aperture,Reset};
    if (Car && !Crossing) {FollowView.Mount=Car;FollowView.bTranslateOnly=true;}
    SetEye(FollowView);
}

