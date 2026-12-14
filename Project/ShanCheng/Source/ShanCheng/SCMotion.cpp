#include "SCActors.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/Skeleton.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace SCMotion {
constexpr int32 Samples=60;
enum ETakes : int32 {Idle,Walk,Run,Jump,Fall,Land,TakeCount};
struct FStride
{
    float Duration=1.f;
    float Distance=148.f;
    float PhaseOffset=0.f;
    float Nominal=155.f;
    FVector4f Feet[Samples];
    FStride() {for (FVector4f& V:Feet) V=FVector4f(0.f,8.f,0.f,8.f);}
};
static FStride GSteps[2];
static bool bExtracted=false;

static FTransform PoseBone(UAnimSequence* Take,const FReferenceSkeleton& Ref,int32 Bone,double Time)
{
    FTransform Result=FTransform::Identity;
    const FAnimExtractContext Context(Time,false,FDeltaTimeRecord(),true);
    for (int32 B=Bone;B>=0;B=Ref.GetParentIndex(B))
    {
        FTransform Local;
        Take->GetBoneTransform(Local,FSkeletonPoseBoneIndex(B),Context,false);
        if (B==0) Local.SetTranslation(FVector::ZeroVector);
        Result=Result*Local;
    }
    return Result;
}
static void Analyse(UAnimSequence* Take,FStride& Track,float Guess)
{
    Track.Duration=Take ? FMath::Max(.2f,Take->GetPlayLength()) : 1.f;
    Track.Distance=Track.Duration*Guess;
    Track.Nominal=Guess;
    if (!Take || !Take->GetSkeleton()) return;
    const FReferenceSkeleton& Ref=Take->GetSkeleton()->GetReferenceSkeleton();
    const int32 A=Ref.FindBoneIndex(TEXT("foot_l")),B=Ref.FindBoneIndex(TEXT("foot_r"));
    if (A<0 || B<0) return;
    float Lead=-1.e6f;
    FVector4f Temp[Samples];
    int32 Start=0;
    for (int32 I=0;I<Samples;++I)
    {
        const double T=double(I)*Track.Duration/Samples;
        FVector L=PoseBone(Take,Ref,A,T).GetLocation();
        FVector R=PoseBone(Take,Ref,B,T).GetLocation();
        Temp[I]=FVector4f(L.Y,L.Z,R.Y,R.Z);
        const float Diff=(float)(L.Y-R.Y);
        if (Diff>Lead) { Start=I;Lead=Diff; }
    }
    Track.PhaseOffset=float(Start)/Samples;
    TArray<float> Speeds;
    for (int32 I=0;I<Samples;++I)
    {
        const int32 F=(I+Start)%Samples;
        const FVector4f& P=Temp[F];
        const FVector4f D=(Temp[(F+2)%Samples]-Temp[(F+Samples-2)%Samples])*(Samples/(4.f*Track.Duration));
        Track.Feet[I]=P;
        if (P.Y<13.5f && D.X<-20.f) Speeds.Add(-D.X);
        if (P.W<13.5f && D.Z<-20.f) Speeds.Add(-D.Z);
    }
    if (Speeds.Num()>3)
    {
        Speeds.Sort();
        Track.Nominal=FMath::Clamp(Speeds[Speeds.Num()/2],Guess*.78f,Guess*1.32f);
        Track.Distance=Track.Nominal*Track.Duration;
    }
    UE_LOG(LogTemp,Display,TEXT("SC clip %s | period %.3f s | plant phase %.3f | stance %.1f cm/s | %d samples"),
        *Take->GetName(),Track.Duration,Track.PhaseOffset,Track.Nominal,Speeds.Num());
}
static float Phase(float P) { return P-FMath::FloorToFloat(P); }
static float Smooth(float Value) { Value=FMath::Clamp(Value,0.f,1.f);return Value*Value*(3.f-2.f*Value); }
static float Damp(float A,float B,float K,float Dt) { return FMath::Lerp(A,B,1.f-FMath::Exp(-K*FMath::Min(.1f,Dt))); }
static float MatchPlant(const FStride& Track,FVector4f Now,float Preferred)
{
    // Match both feet on launch from idle. Airborne samples are penalised when standing on the ground.
    float Cost=BIG_NUMBER;int32 Best=0;
    for (int32 I=0;I<Samples;++I)
    {
        FVector4f D=Track.Feet[I]-Now;
        const float E=FMath::Square(D.X)+FMath::Square(D.Z)+2.f*(D.Y*D.Y+D.W*D.W)
            +36.f*(1.f-FMath::Cos(2.f*PI*(float(I)/Samples-Preferred)));
        if (E<Cost) { Cost=E; Best=I; }
    }
    return float(Best)/Samples;
}
#include "SCRecorded.inl"
#include "SCSole.inl"
// All samples are bone-local LBS offsets. Only project the two rows that
// matter to a support plane rather than skinning the whole trainer on CPU.
static double SoleSupport(int32 StyleId, bool Right, const FTransform& Heel, const FTransform& Toe, FVector* Source=nullptr)
{
    const int32 Type=StyleId==13?1:(StyleId==14 || StyleId==16 || StyleId==17 || StyleId==27 || StyleId==29)?2:0;
    const int32* Span=SCSoleRange[Type*2+(Right?1:0)];
    const FVector A=Heel.InverseTransformVectorNoScale(FVector::UpVector)*Heel.GetScale3D();
    const FVector B=Toe.InverseTransformVectorNoScale(FVector::UpVector)*Toe.GetScale3D();
    const double Delta=Toe.GetLocation().Z-Heel.GetLocation().Z;
    double Lowest=1.e10;
    int32 Index=0;
    for (int32 I=Span[0];I<Span[0]+Span[1];++I)
    {
        const auto& V=SCSoleCloud[I];
        const double Z=A.X*V.HX+A.Y*V.HY+A.Z*V.HZ+B.X*V.TX+B.Y*V.TY+B.Z*V.TZ+V.ToeBlend*Delta;
        if (Z<Lowest) {Lowest=Z;Index=I;}
    }
    if (Source)
    {
        const auto& V=SCSoleCloud[Index];
        *Source=FMath::Lerp(Heel.GetLocation(),Toe.GetLocation(),(double)V.ToeBlend)
            +Heel.TransformVector(FVector(V.HX,V.HY,V.HZ))+Toe.TransformVector(FVector(V.TX,V.TY,V.TZ));
    }
    return Lowest+Heel.GetLocation().Z;
}
struct FBody
{
    FCompactPose& P;
    FCompactPoseBoneIndex Bone(FName Key) const
    {
        const FBoneContainer& B=P.GetBoneContainer();
        return B.MakeCompactPoseIndex(FMeshPoseBoneIndex(B.GetPoseBoneIndexForBoneName(Key)));
    }
    FTransform CS(FCompactPoseBoneIndex I) const
    {
        FTransform X=FTransform::Identity;
        for (;I.GetInt()>=0;I=P.GetParentBoneIndex(I)) X=X*P[I];
        return X;
    }
    void Rotate(FCompactPoseBoneIndex I,FQuat Q)
    {
        if (I.GetInt()<0) return;
        const FQuat Parent=CS(P.GetParentBoneIndex(I)).GetRotation();
        FQuat R=Parent.Inverse()*Q*Parent*P[I].GetRotation();
        P[I].SetRotation(R.GetNormalized());
    }
    void Tilt(FName Name,const FVector& Axis,float Degrees)
    {
        if (FMath::Abs(Degrees)>.016f) Rotate(Bone(Name),FQuat(Axis,FMath::DegreesToRadians(Degrees)));
    }
    void Aim(FName Joint,FName Child,FVector D,float Alpha)
    {
        if (Alpha<.001f) return;
        const auto J=Bone(Joint),C=Bone(Child);
        if (J.GetInt()<0 || C.GetInt()<0) return;
        const FVector V=(CS(C).GetLocation()-CS(J).GetLocation()).GetSafeNormal();
        const FQuat Turn=FQuat::FindBetweenNormals(V,D.GetSafeNormal());
        Rotate(J,FQuat::Slerp(FQuat::Identity,Turn,FMath::Min(1.f,Alpha)));
    }
    void ArmTarget(bool Right,const FVector& Target,const FVector& BendHint,float Strength)
    {
        FName Upper=Right?TEXT("upperarm_r"):TEXT("upperarm_l");
        FName Mid=Right?TEXT("lowerarm_r"):TEXT("lowerarm_l");
        FName Wrist=Right?TEXT("hand_r"):TEXT("hand_l");
        auto S=Bone(Upper),E=Bone(Mid),F=Bone(Wrist);
        if (S.GetInt()<0 || E.GetInt()<0 || F.GetInt()<0) return;
        FVector Start=CS(S).GetLocation(),Elbow=CS(E).GetLocation(),Hand=CS(F).GetLocation();
        double A=FVector::Dist(Start,Elbow),B=FVector::Dist(Elbow,Hand);
        FVector To=(Target-Start).GetSafeNormal();
        double Len=FMath::Clamp(FVector::Dist(Start,Target),FMath::Abs(A-B)+.18,A+B-.01);
        double Along=(A*A-B*B+Len*Len)/(2.*Len);
        FVector Pole=(BendHint-To*FVector::DotProduct(To,BendHint)).GetSafeNormal();
        FVector Pivot=Start+To*Along+Pole*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
        Aim(Upper,Mid,Pivot-Start,Strength);
        Aim(Mid,Wrist,Target-CS(E).GetLocation(),Strength);
    }
    // Share a 10.4 cm long handle. Place the inside of the middle
    // knuckle, not the wrist, at the requested contact point.
    void GripLoad(bool Right,FVector Rest,FVector Hook,float Meet,float Weight)
    {
        if (Weight<=.001f) return;
        const double X=Right?-1.:1.;
        const FVector Pole(X*.48,-.52,-.86);
        const FVector Goal=FMath::Lerp(Rest,Hook+FVector(1.47*X,-1.38,6.9),Meet);
        ArmTarget(Right,Goal,Pole,Weight);
        const FVector Palm(.038*X,.119+.061*Meet,-1.);
        const FVector Up(.004*X,1.,.144);
        const FVector Curl(-X,-.04,-.048);
        WorkHand(Right,Palm,Up,Curl,Weight);
        if (Meet>.009f && Weight>.96f)
        {
            auto A=Bone(Right?TEXT("middle_01_r"):TEXT("middle_01_l"));
            auto B=Bone(Right?TEXT("middle_02_r"):TEXT("middle_02_l"));
            auto H=Bone(Right?TEXT("hand_r"):TEXT("hand_l"));
            if (A.GetInt()<0 || B.GetInt()<0 || H.GetInt()<0) return;
            auto Here=FMath::Lerp(CS(A).GetLocation(),CS(B).GetLocation(),.547)+FVector(0,0,2.171);
            const FVector Next=CS(H).GetLocation()+(Hook-Here).GetClampedToMaxSize(5.4)*Meet;
            ArmTarget(Right,Next,Pole,1.f);
            WorkHand(Right,Palm,Up,Curl,1.f);
        }
    }
    void PlantAt(bool Right,const FVector& Target,const FVector& BendHint,float Weight)
    {
        if (Weight<.002f) return;
        FName Hip=Right?TEXT("thigh_r"):TEXT("thigh_l");
        FName Knee=Right?TEXT("calf_r"):TEXT("calf_l");
        FName FootName=Right?TEXT("foot_r"):TEXT("foot_l");
        auto Root=Bone(Hip),Mid=Bone(Knee),End=Bone(FootName);
        if (Root.GetInt()<0 || Mid.GetInt()<0 || End.GetInt()<0) return;
        const FVector H=CS(Root).GetLocation(),K=CS(Mid).GetLocation(),A=CS(End).GetLocation();
        const double U=FVector::Distance(H,K),L=FVector::Distance(K,A);
        const FVector D=(Target-H).GetSafeNormal();
        const double Span=FMath::Clamp(FVector::Distance(H,Target),FMath::Abs(U-L)+1.,U+L-.1);
        const double Depth=(U*U-L*L+Span*Span)/(2.*Span);
        const FVector Pole=(BendHint-D*FVector::DotProduct(D,BendHint)).GetSafeNormal();
        const FVector Corner=H+D*Depth+Pole*FMath::Sqrt(FMath::Max(0.,U*U-Depth*Depth));
        Aim(Hip,Knee,Corner-H,Weight);
        Aim(Knee,FootName,Target-CS(Mid).GetLocation(),Weight);
        Aim(FootName,Right?TEXT("ball_r"):TEXT("ball_l"),FVector(.08,1.,-.284),Weight);
    }
    void ShoulderGrip(float H)
    {
        // Components use anatomical left +X, fore +Y. The carrying pole rests across the deltoid.
        const auto Shoulder=Bone(TEXT("upperarm_l"));
        if (Shoulder.GetInt()<0) return;
        FVector Seat=CS(Shoulder).GetLocation()+FVector(-3.35,1.64,7.18);
        ArmTarget(false,Seat+FVector(6.15,29.65,3.28),FVector(.329,.084,-1.),H);
        FVector Length=FVector(-1.,.018,.007).GetSafeNormal();
        Aim(TEXT("hand_l"),TEXT("middle_01_l"),Length,H);
        const auto Index=Bone(TEXT("index_01_l")),Small=Bone(TEXT("pinky_01_l"));
        if (Index.GetInt()<0 || Small.GetInt()<0) return;
        FVector Spread=(CS(Index).GetLocation()-CS(Small).GetLocation());
        Spread=(Spread-Length*FVector::DotProduct(Length,Spread)).GetSafeNormal();
        double Theta=FMath::Atan2(FVector::DotProduct(Length,FVector::CrossProduct(Spread,-FVector::RightVector)),
            FVector::DotProduct(Spread,-FVector::RightVector));
        Rotate(Bone(TEXT("hand_l")),FQuat(Length,Theta*H));
        auto Wrap=[&](FName First,FName Middle,FName Tip,double Curl)
        {
            Aim(First,Middle,FVector(-.275,.008,-1.),H);
            Aim(Middle,Tip,FVector(1.,.02,Curl),H);
            Tilt(Tip,FVector::RightVector,-28.f*H);
        };
        Wrap(TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l"),-.61);
        Wrap(TEXT("middle_01_l"),TEXT("middle_02_l"),TEXT("middle_03_l"),-.23);
        Wrap(TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l"),-.43);
        Wrap(TEXT("pinky_01_l"),TEXT("pinky_02_l"),TEXT("pinky_03_l"),-.73);
        Aim(TEXT("thumb_01_l"),TEXT("thumb_02_l"),FVector(-.44,-.77,-.56),H);
        Aim(TEXT("thumb_02_l"),TEXT("thumb_03_l"),FVector(-.77,.04,-.49),H);
    }
    void WorkHand(bool RightArm,const FVector& Along,const FVector& Top,const FVector& In,float Alpha)
    {
        if (Alpha<=.01f) return;
        const auto Hand=Bone(RightArm?TEXT("hand_r"):TEXT("hand_l"));
        const auto A=Bone(RightArm?TEXT("index_01_r"):TEXT("index_01_l"));
        const auto D=Bone(RightArm?TEXT("pinky_01_r"):TEXT("pinky_01_l"));
        if (Hand.GetInt()<0 || A.GetInt()<0 || D.GetInt()<0) return;
        const FVector Length=Along.GetSafeNormal();
        Aim(RightArm?TEXT("hand_r"):TEXT("hand_l"),RightArm?TEXT("middle_01_r"):TEXT("middle_01_l"),Length,Alpha);
        const auto Project=[&](FVector Q){return (Q-Length*FVector::DotProduct(Length,Q)).GetSafeNormal();};
        const FVector Spread=Project(CS(A).GetLocation()-CS(D).GetLocation());
        FVector Wanted=Project(Top);
        const double Turn=FMath::Atan2(FVector::DotProduct(Length,FVector::CrossProduct(Spread,Wanted)),FVector::DotProduct(Spread,Wanted));
        Rotate(Hand,FQuat(Length,Turn*Alpha));
        FVector Curl=In.GetSafeNormal();
        auto Close=[&](FName Prox,FName Mid,FName Dist,double Tight)
        {
            Aim(Prox,Mid,(Length*.24+Curl*Tight).GetSafeNormal(),Alpha);
            Aim(Mid,Dist,(Curl*.44-Length*Tight).GetSafeNormal(),Alpha);
        };
        if (RightArm)
        {
            Close(TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r"),.69);
            Close(TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r"),.87);
            Close(TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r"),.93);
            Close(TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r"),.88);
            Aim(TEXT("thumb_01_r"),TEXT("thumb_02_r"),Curl+Length*.47+Wanted*.25,Alpha);
            Aim(TEXT("thumb_02_r"),TEXT("thumb_03_r"),Length-Wanted*.44,Alpha);
        }
        else
        {
            Close(TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l"),.67);
            Close(TEXT("middle_01_l"),TEXT("middle_02_l"),TEXT("middle_03_l"),.83);
            Close(TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l"),.9);
            Close(TEXT("pinky_01_l"),TEXT("pinky_02_l"),TEXT("pinky_03_l"),.92);
            Aim(TEXT("thumb_01_l"),TEXT("thumb_02_l"),Curl+Length*.53+Wanted*.24,Alpha);
            Aim(TEXT("thumb_02_l"),TEXT("thumb_03_l"),Length-Wanted*.49,Alpha);
        }
    }
#include "SCGrip.inl"
    void LiftPelvis(float Amount)
    {
        const auto H=Bone(TEXT("pelvis"));
        if (H.GetInt()<0) return;
        P[H].AddToTranslation(CS(P.GetParentBoneIndex(H)).InverseTransformVectorNoScale(FVector(0,0,Amount)));
    }
    float MaxReach(bool Right,FVector Goal)
    {
        auto A=Bone(Right?TEXT("thigh_r"):TEXT("thigh_l"));
        auto B=Bone(Right?TEXT("calf_r"):TEXT("calf_l"));
        auto C=Bone(Right?TEXT("foot_r"):TEXT("foot_l"));
        if (A.GetInt()<0 || B.GetInt()<0 || C.GetInt()<0) return 0.f;
        FVector H=CS(A).GetLocation(),M=CS(B).GetLocation(),End=CS(C).GetLocation();
        double Leg=FVector::Dist(H,M)+FVector::Dist(M,End)-.51;
        return Goal.Z+FMath::Sqrt(FMath::Max(1.,Leg*Leg-FVector::DistSquared2D(Goal,H)))-H.Z;
    }
    void Foot(bool Right,float Offset)
    {
        const auto Thigh=Bone(Right ? TEXT("thigh_r") : TEXT("thigh_l"));
        const auto Calf=Bone(Right ? TEXT("calf_r") : TEXT("calf_l"));
        const auto Ankle=Bone(Right ? TEXT("foot_r") : TEXT("foot_l"));
        if (Ankle.GetInt()<0 || Calf.GetInt()<0 || Thigh.GetInt()<0) return;
        const FTransform Old=CS(Ankle);
        const FVector H=CS(Thigh).GetLocation(),K=CS(Calf).GetLocation(),A=Old.GetLocation();
        const double L1=FVector::Distance(H,K),L2=FVector::Distance(K,A);
        if (FMath::Abs(Offset)<.035) return;
        const FVector Goal=A+FVector(0,0,Offset);
        const FVector D=(Goal-H).GetSafeNormal();
        const double Len=FMath::Clamp(FVector::Distance(Goal,H),FMath::Abs(L1-L2)+.01,L1+L2-.012);
        const FVector B=K-H;
        FVector Bend=(B-D*FVector::DotProduct(B,D)).GetSafeNormal();
        if (Bend.IsNearlyZero()) Bend=FVector(0,1,0);
        const double T=(L1*L1-L2*L2+Len*Len)/(2.*Len);
        const FVector Joint=H+D*T+Bend*FMath::Sqrt(FMath::Max(0.,L1*L1-T*T));
        Rotate(Thigh,FQuat::FindBetweenVectors(K-H,Joint-H));
        Rotate(Calf,FQuat::FindBetweenVectors(CS(Ankle).GetLocation()-Joint,Goal-Joint));
        Rotate(Ankle,Old.GetRotation()*CS(Ankle).GetRotation().Inverse());
    }
};
struct FProxy final : FAnimInstanceProxy
{
    explicit FProxy(UAnimInstance* Obj):FAnimInstanceProxy(Obj){}
    UAnimSequence* Clips[TakeCount]{};
    float Thrust=0.f,Elapsed=0.f,Cycle=.7f,Mask=0.f,Jog=0.f,Air=0.f,Drop=0.f,Scale=1.f;
    FVector PackageTouch=FVector::ZeroVector;
    float Tote=0.f,Pick=0.f,Offer=0.f,BagLeft=0.f,MeetLeft=0.f;
    FVector HookLeft=FVector::ZeroVector;
    float ServoPitch=0.f,Seat=0.f,Wheel=0.f,Head=0.f,Speech=-1.f,Lean=0.f,Greet=0.f,Reach=0.f,Carry=0.f,Canopy=0.f;
    float Left=0.f,Right=0.f,AirSeconds=0.f,Landing=1.f,Offset=0.f;
    float Slide=-1.f,Grasp=0.f,Serving=0.f;
    FVector AtCounter[2]={FVector::ZeroVector,FVector::ZeroVector};
    FQuat SkimmerOrientation=FQuat::Identity;
    float StairAlpha=0.f,Steepness=0.f,StepPhase=0.f;
    FVector Tread[2]={FVector::ZeroVector,FVector::ZeroVector},ShoeAxis[2]={FVector::ZeroVector,FVector::ZeroVector};
    FVector Pull=FVector::ZeroVector,FootOnRoad=FVector::ZeroVector;
    bool bPriorStop=true,bCrowd=false,bSportRim=false;
    ERecord WalkSet=ERecord::StepB,AtRest=ERecord::Ready,Line=ERecord::Explain;
    float Words=0.f,Verse=0.f,Fast=0.f,Slope=0.f,Handler=-1.f,Turn=0.f;
    int32 StreetRole=0,Style=0;
    virtual void PreUpdate(UAnimInstance* Base,float Dt) override
    {
        FAnimInstanceProxy::PreUpdate(Base,Dt);
        const USCLocomotion* Anim=CastChecked<USCLocomotion>(Base);
        ASCRider* Body=Cast<ASCRider>(Anim->TryGetPawnOwner());
        if (!Body || Anim->Takes.Num()!=TakeCount) return;
        for (int32 I=0;I<TakeCount;++I) Clips[I]=Anim->Takes[I].Get();
        Elapsed+=Dt;
        Scale=Body->StrideScale;
        bCrowd=Body->bCivilian;
        Offset=Body->StrideOffset;StreetRole=Body->StreetRole; Style=Body->Style;
        // Use the same captured idle sample for casting comparisons only.
        static const bool CastingReference=FParse::Param(FCommandLine::Get(),TEXT("SCPortraits"));
        if (CastingReference && !bCrowd) {Elapsed=5.244f;Offset=0.f;}
        Handler=Body->HandleTime;
        const int32 Seed=(int32)(Offset*373.f)+17*Style;
        WalkSet=bCrowd ? ((Seed%3)==0 ? ERecord::StepA : (Seed%3)==1 ? ERecord::StepB : ERecord::StepC) : ERecord::Brisk;
        AtRest=(bCrowd && Style!=13 && (Seed%3)==0)?ERecord::Shift:ERecord::Ready;
        Line=Style==13?ERecord::Listen : Style==17?ERecord::Explain : Style==23 ? ERecord::Shrug : (Seed%2 ? ERecord::Discuss:ERecord::Chat);
        Turn=Damp(Turn,FMath::Clamp(Body->TurnRate,-1.f,1.f),8.f,Dt);
        Slope=Damp(Slope,Body->StepGrade,11.f,Dt);
        const float Speed=Body->MovementSpeed/Scale;
        const float Wanted=Smooth((Speed-8.f)/112.f);
        Mask=Damp(Mask,Style==33 ? Smooth((Speed-3.f)/52.f) : Wanted,Style==33?21.f:15.21f,Dt);
        Jog=Damp(Jog,Smooth((Speed-178.f)/117.f),13.f,Dt);
        Fast=Damp(Fast,Smooth((Speed-302.f)/120.f),12.f,Dt);
        if (Speed>19.f && bPriorStop && !Body->bFallingNow)
        {
            if (bCrowd) Cycle=Phase(.76f+Offset);
            else
            {
                const FTransform M=Body->GetMesh()->GetComponentTransform();
                const FVector L=M.InverseTransformPosition(Body->GetMesh()->GetSocketLocation(TEXT("foot_l")));
                const FVector R=M.InverseTransformPosition(Body->GetMesh()->GetSocketLocation(TEXT("foot_r")));
                Cycle=Bank.bReady?Bank.Get(WalkSet).FindPhase(FVector4f(L.Y,L.Z,R.Y,R.Z),Cycle):
                    MatchPlant(GSteps[0],FVector4f(L.Y,L.Z,R.Y,R.Z),Cycle);
            }
            bPriorStop=false;
        }
        if (Speed<7.f && Mask<.12f) bPriorStop=true;
        float Distance=FMath::Lerp(GSteps[0].Distance,GSteps[1].Distance,Jog);
        if (Bank.bReady)
        {
            const float RunSpan=FMath::Lerp(Bank.Get(ERecord::Jog).Distance,Bank.Get(ERecord::Sprint).Distance,Fast);
            Distance=FMath::Lerp(Bank.Get(WalkSet).Distance,RunSpan,Jog);
            Distance=FMath::Lerp(Distance,Bank.Get(ERecord::Rise).Distance,FMath::Max(0.f,Slope)*.54f);
        }
        Cycle=Phase(Cycle+Dt*FMath::Clamp(Speed/FMath::Max(44.f,Distance),0.f,2.6f));
        StairAlpha=Body->StairWeight;Steepness=Body->StairPitch;
        StepPhase=Body->PlantPhase;
        if (StairAlpha>.002f)
        {
            auto M=Body->GetMesh()->GetComponentTransform();
            for (int32 I=0;I<2;++I)
            {
                Tread[I]=M.InverseTransformPosition(Body->AnkleWorld[I]);
                ShoeAxis[I]=M.InverseTransformVectorNoScale(Body->ToeDir[I]);
            }
            float OffsetPhase=Phase(StepPhase-Cycle+.5f)-.5f;
            Cycle=Phase(Cycle+OffsetPhase*StairAlpha*FMath::Min(1.f,Dt*20.f));
        }
        AirSeconds=Body->AirTime;
        Landing=Body->LandingAge;
        Air=Damp(Air,Body->bFallingNow ? 1.f : 0.f,20.f,Dt);
        Thrust=Damp(Thrust,FMath::Min(1.f,Body->Jets*1.68f),16.f,Dt);
        Drop=Damp(Drop,Body->GetVelocity().Z<-70 ? 1.f : 0.f,11.f,Dt);
        Seat=Body->SitAmount;Wheel=Body->CarSteering;bSportRim=Body->bSportRim;
        Slide=Body->SlideSeat;Grasp=Body->GraspWeight;
        if (Slide>=0.f)
        {
            const FTransform ActorMesh=Body->GetMesh()->GetComponentTransform();
            Pull=ActorMesh.InverseTransformPosition(Body->DoorHandle);
            FootOnRoad=ActorMesh.InverseTransformPosition(Body->PlantedToe);
        }
        Left=Body->FootLeft;Right=Body->FootRight;
        Head=Damp(Head,FMath::Clamp(Body->LookYaw,-56.f,56.f),7.6f,Dt);
        if (Style==33) ServoPitch=Damp(ServoPitch,FMath::Clamp(Body->FocusPitch,-19.f,12.f),10.f,Dt);
        Lean=Body->BodyLean;
        Speech=Body->TalkAge;Greet=Body->Wave;
        Words=Damp(Words,Speech>=0.f?1.f:0.f,Speech>=0.f?6.61f:5.19f,Dt);
        if (Speech>=0.f) Verse=Speech;
        else Verse+=Dt;
        Reach=Body->Reach;Canopy=Body->Umbrella;Carry=Body->ShoulderLoad;
        Tote=Body->ParcelBlend;Pick=Body->ParcelReach;Offer=Body->ParcelGive;
        MeetLeft=Body->LeftMeet;BagLeft=Body->LeftCarry;
        if (MeetLeft>.001f) HookLeft=Body->GetMesh()->GetComponentTransform().InverseTransformPosition(Body->LeftGrip);
        if (Pick>.001f || Offer>.001f) PackageTouch=Body->GetMesh()->GetComponentTransform().InverseTransformPosition(Body->ParcelGrip);
        Serving=Body->CounterAge;
        if (Serving>0.f)
        {
            const auto Comp=Body->GetMesh()->GetComponentTransform();
            AtCounter[0]=Comp.InverseTransformPosition(Body->RightTarget);
            AtCounter[1]=Comp.InverseTransformPosition(Body->LeftTarget);
            SkimmerOrientation=Comp.GetRotation().Inverse()*Body->WorkTool;
        }
    }
    void Extract(FPoseContext& Out,int32 Index,double T,bool Loop=true)
    {
        Out.ResetToRefPose();
        UAnimSequence* A=Clips[Index];
        if (!A) return;
        const double Duration=FMath::Max(.01,(double)A->GetPlayLength());
        const double Time=Loop ? FMath::Fmod(T,Duration) : FMath::Clamp(T,0.,Duration);
        FAnimationPoseData Data(Out);
        A->GetAnimationPose(Data,FAnimExtractContext(Time,false,FDeltaTimeRecord(),Loop));
        if (Out.Pose.GetNumBones()) Out.Pose[FCompactPoseBoneIndex(0)].SetTranslation(FVector::ZeroVector);
    }
    void Layer(FPoseContext& Out,int32 Index,double T,float Weight,bool Loop=true)
    {
        if (Weight<.002f || !Clips[Index]) return;
        if (Weight>.998f) {Extract(Out,Index,T,Loop);return;}
        FPoseContext Other(Out);
        Extract(Other,Index,T,Loop);
        FAnimationPoseData Main(Out),Second(Other);
        FAnimationRuntime::BlendTwoPosesTogetherInPlace(Main,Second,1.f-Weight);
    }
    void StreetPose(FCompactPose& P) const
    {
        const float T=Elapsed*(.928f+.126f*Offset)+Offset*12.971f;
        // Park the receiver's servos while listening. The human idle
        // looks away and shifts its weight in the middle of a line.
        if (Style==33) Bank.Loop(P,ERecord::Ready,.51f+.029f*FMath::Sin(Elapsed*.82f));
        else Bank.Loop(P,AtRest,T);
        const bool Standing=StreetRole!=5;
        const float IdleBias=(1.f-Mask)*(1.f-Seat)*(1.f-Air);
        const float Free=FMath::Max(0.f,1.f-FMath::Max3(Greet,Reach,Canopy))*IdleBias;
        if (StreetRole==5)
        {
            Bank.Loop(P,ERecord::Sitting,T,IdleBias);
        }
        else if ((StreetRole==3 || StreetRole==4) && Free>.001f)
        {
            const float Beat=.5f+.5f*FMath::Sin(T*.731f);
            const float Weight=Smooth((Beat-.21f)*1.99f)*(1.f-Words)*Free;
            Bank.Loop(P,ERecord::Dance,T*(StreetRole==3?.806f:.921f),Weight);
        }
        else if (StreetRole==1 || StreetRole>=6)
        {
            float Act=Smooth(.571f+.56f*FMath::Sin(T*1.06f));
            Bank.Loop(P,ERecord::Interact,T*.69f,.72f*Act*Free*(1.f-Words),true,true);
        }
        else if (bCrowd && Style<13 && Offset>.568f && Carry<.01f && Standing)
        {
            float Fold=Smooth(.21f+.853f*FMath::Sin(.64f*T));
            Bank.Loop(P,ERecord::Folded,T,.963f*Fold*Free*(1.f-Words),true,true);
        }
        if (Mask>.002f && Seat<.999f)
        {
            if (Jog<.999f) Bank.Get(WalkSet).Pose(P,Cycle,Mask);
            if (Jog>.002f && Fast<.999f) Bank.Get(ERecord::Jog).Pose(P,Cycle,Jog*Mask);
            if (Fast>.002f) Bank.Get(ERecord::Sprint).Pose(P,Phase(Cycle+.5f),Fast*Mask);
            if (Slope>.112f) Bank.Get(ERecord::Rise).Pose(P,Cycle,.54f*Slope*Mask);
            if (Slope<-.112f) Bank.Get(ERecord::Descent).Pose(P,Phase(Cycle+.49f),.33f*(-Slope)*Mask,true);
        }
        if (Words>.002f)
        {
            const float Busy=FMath::Max(BagLeft,Tote);
            const float Strength=(Carry>.001f?.29f:Line==ERecord::Chat?.72f:.48f)*Words*Free*(1.f-.93f*Busy);
            Bank.Loop(P,Line,Verse*.926f+Offset*1.414f,Strength,true,true);
        }
        if (Handler>=0.f && Handler<.829f && Seat<.3f)
        {
            const float Part=FMath::Clamp(Handler/.817f,0.f,1.f);
            Bank.Get(ERecord::PickUp).Pose(P,Part,FMath::Sin(Part*PI)*.864f,true);
        }
    }
    virtual bool Evaluate(FPoseContext& Out) override
    {
        if (!Clips[Idle]) {Out.ResetToRefPose();return true;}
        if (Bank.bReady)
        {
            Out.ResetToRefPose();
            StreetPose(Out.Pose);
        }
        else Extract(Out,Idle,Elapsed+Offset*5.817f);
        if (!Bank.bReady && Mask>.002f && Seat<.999f)
        {
            Layer(Out,Walk,Phase(Cycle+GSteps[0].PhaseOffset)*GSteps[0].Duration,Mask);
            Layer(Out,Run,Phase(Cycle+GSteps[1].PhaseOffset)*GSteps[1].Duration,Jog*Mask);
        }
        if (Air>.002f)
        {
            Layer(Out,Jump,AirSeconds*.811+.13,Air*(1.f-Thrust),false);
            Layer(Out,Fall,Elapsed,Air*Drop*(1.f-Thrust));
            if (Thrust>.002f) Layer(Out,Idle,Elapsed,Thrust);
        }
        if (Landing<.33f) Layer(Out,Land,Landing+.01f,.83f*(1.-Smooth(Landing/.33f)),false);
        FBody B{Out.Pose};
        if (Air<.02f && Seat<.15f && StreetRole!=5)
        {
            // Keep a double support in quiet standing. Walking, toe-off, dance
            // and boarding retain their recorded swing. Contact corrects the
            // actual underside of the skinned shoe, including toe flexion.
            const float FlatWeight=1.f-StairAlpha;
            if (FlatWeight>.001f)
            {
                const bool Active=StreetRole==3 || StreetRole==4;
                const float Standing=Active?0.f:1.f-Smooth(Mask*1.61f);
                const float LiftOff=Smooth((Landing-.032f)*6.31f);
                const float Plant=(Slide>=.0f?1.f-Smooth(Slide/.151f):1.f)*LiftOff;
                float Z[2]={};
                float Sink=0.f;
                for (int32 J=0;J<2;++J)
                {
                    auto Heel=B.Bone(J?TEXT("foot_r"):TEXT("foot_l"));
                    auto Tip=B.Bone(J?TEXT("ball_r"):TEXT("ball_l"));
                    if (Heel.GetInt()<0 || Tip.GetInt()<0) continue;
                    const FTransform Ankle=B.CS(Heel);
                    const double Bottom=SoleSupport(Style,J!=0,Ankle,B.CS(Tip));
                    const float Pressure=FMath::Max(Standing,1.f-Smooth((float)(Bottom-.28)*.317f));
                    const float Correction=FMath::Clamp((float)(-.161-Bottom),-6.7f,6.1f)*Pressure;
                    Z[J]=((J?Right:Left)/Scale+Correction)*Plant*FlatWeight;
                    if (Z[J]<0.f)
                    {
                        const FVector AimAt=Ankle.GetLocation()+FVector(0,0,Z[J]);
                        Sink=FMath::Min(Sink,FMath::Max(-6.6f,B.MaxReach(J!=0,AimAt))*Plant*FlatWeight);
                    }
                }
                const float Pelvis=FMath::Min(Sink,FMath::Max(-8.f,FMath::Min(Z[0],Z[1])*.77f));
                const float Y0=Pelvis-Pick*10.5f;
                B.LiftPelvis(Y0);
                B.Foot(false,Z[0]-Y0);
                B.Foot(true,Z[1]-Y0);
            }
            if (StairAlpha>.001f)
            {
                const float MaxUp=FMath::Min(B.MaxReach(false,Tread[0]),B.MaxReach(true,Tread[1]));
                const float Key=FMath::Sin(StepPhase*UE_TWO_PI*2.f);
                float Height=FMath::Clamp(FMath::Min(MaxUp,-.73f+1.56f*Key),-24.f,5.f);
                B.LiftPelvis(Height*StairAlpha);
                for (int32 K=0;K<2;++K)
                {
                    B.PlantAt(K!=0,Tread[K],FVector(K?.09:-.09,1.,.102),StairAlpha);
                    B.Aim(K?TEXT("foot_r"):TEXT("foot_l"),K?TEXT("ball_r"):TEXT("ball_l"),ShoeAxis[K],StairAlpha);
                }
                B.Tilt(TEXT("spine_02"),FVector::ForwardVector,-Steepness*5.45f*StairAlpha);
                B.Tilt(TEXT("spine_04"),FVector::ForwardVector,-Steepness*3.65f*StairAlpha);
                B.Tilt(TEXT("head"),FVector::ForwardVector,-4.2f*StairAlpha);
            }
        }
        if (Thrust>.012f)
        {
            const float Pulse=FMath::Sin(Elapsed*4.3f);
            for (int K=0;K<2;++K)
            {
                const float Side=K?-1.f:1.f;
                B.PlantAt(K!=0,FVector(Side*16.3,-4.f+Side*9.3,16.83+Side*2.78+Pulse*1.157),FVector(Side*.13,1.,.145),Thrust);
                B.Aim(K?TEXT("foot_r"):TEXT("foot_l"),K?TEXT("ball_r"):TEXT("ball_l"),FVector(Side*.065,1.,-.307),Thrust);
                B.Aim(K?TEXT("upperarm_r"):TEXT("upperarm_l"),K?TEXT("lowerarm_r"):TEXT("lowerarm_l"),FVector(Side*.593,-.39,-1.),Thrust);
                B.Aim(K?TEXT("lowerarm_r"):TEXT("lowerarm_l"),K?TEXT("hand_r"):TEXT("hand_l"),FVector(Side*.312,.33,-1.),Thrust);
            }
            B.Tilt(TEXT("spine_02"),FVector::ForwardVector,-Thrust*(6.41f+Jog*6.5f+Fast*1.5f));
            B.Tilt(TEXT("head"),FVector::ForwardVector,Thrust*5.74f);
        }
        const float Nodding=Speech>=0 ? FMath::Sin(7.79f*Speech)*2.26f+FMath::Sin(2.11f*Speech)*3.14f : .7f*FMath::Sin(2.3f*Elapsed+Offset);
        B.Tilt(TEXT("spine_03"),FVector::RightVector,-Lean*7.f-Turn*3.2f);
        B.Tilt(TEXT("spine_02"),FVector::UpVector,Turn*6.1f);
        B.Tilt(TEXT("spine_04"),FVector::UpVector,Head*.14f);
        B.Tilt(TEXT("neck_01"),FVector::UpVector,Head*.29f);
        B.Tilt(TEXT("head"),FVector::UpVector,Head*.57f);
        B.Tilt(TEXT("head"),FVector::ForwardVector,Style==33?.09f*Nodding-ServoPitch:Nodding);
        if (Style==14 || Style==13)
        {
            const float Curve=(Style==14?-5.4f:-2.6f)+.71f*FMath::Sin(Elapsed*1.87f+Offset);
            B.Tilt(TEXT("spine_03"),FVector::ForwardVector,Curve);
            B.Tilt(TEXT("spine_05"),FVector::ForwardVector,Curve*.41f);
            B.Tilt(TEXT("neck_01"),FVector::ForwardVector,-Curve*.61f);
        }
        if (Slide>=0.f)
        {
            auto BlendKey=[&](float Start,float End){return Smooth((Slide-Start)/(End-Start));};
            const float Lower=BlendKey(.291f,.537f)*(1.f-BlendKey(.707f,.886f));
            const float Dip=BlendKey(.0f,.083f)*(1.f-BlendKey(.22f,.317f));
            const float Shut=BlendKey(.65f,.762f)*(1.f-BlendKey(.839f,1.f));
            B.Tilt(TEXT("spine_01"),FVector::ForwardVector,-18.f*Lower-9.f*Dip);
            B.Tilt(TEXT("spine_03"),FVector::ForwardVector,-19.f*Lower-12.f*Dip);
            B.Tilt(TEXT("spine_05"),FVector::ForwardVector,-15.f*Lower-6.f*Dip);
            B.Tilt(TEXT("neck_01"),FVector::ForwardVector,-13.f*Lower+6.f*Dip);
            B.Tilt(TEXT("spine_02"),FVector::RightVector,-15.f*Lower+19.f*Shut);
            B.Tilt(TEXT("spine_04"),FVector::UpVector,-16.f*Lower+14.f*Dip+15.f*Shut);
        }
        if (Seat>.001f)
        {
            B.Tilt(TEXT("spine_02"),FVector::ForwardVector,Seat*4.5f);
            for (int32 I=0;I<2;++I)
            {
                const bool R=I==1;
                const float Sign=R ? -1.f : 1.f;
                B.Aim(R?TEXT("thigh_r"):TEXT("thigh_l"),R?TEXT("calf_r"):TEXT("calf_l"),FVector(Sign*.172,1.,.268),Seat);
                B.Aim(R?TEXT("calf_r"):TEXT("calf_l"),R?TEXT("foot_r"):TEXT("foot_l"),FVector(.045*Sign,.91,-.659),Seat);
                B.Aim(R?TEXT("foot_r"):TEXT("foot_l"),R?TEXT("ball_r"):TEXT("ball_l"),FVector(0,.9,.11),Seat);
                B.Aim(R?TEXT("upperarm_r"):TEXT("upperarm_l"),R?TEXT("lowerarm_r"):TEXT("lowerarm_l"),FVector(Sign*.22,.66,-.91),Seat);
                B.Aim(R?TEXT("lowerarm_r"):TEXT("lowerarm_l"),R?TEXT("hand_r"):TEXT("hand_l"),FVector(Sign*-.29+Wheel*.12,1.,.41+Wheel*Sign*.48),Seat);
            }
        }
        if (Slide>=0.f)
        {
            auto BlendKey=[&](float Start,float End){return Smooth((Slide-Start)/(End-Start));};
            const float StepIn=BlendKey(.233f,.432f);
            const float StepOver=BlendKey(.492f,.713f);
            const float Extend=BlendKey(.395f,.573f);
            const float W=BlendKey(.0f,.075f);
            FVector RightStep=FMath::Lerp(FVector(-10.,1.,8.4),FVector(-56.,39.,58.),StepIn);
            RightStep=FMath::Lerp(RightStep,FVector(-20.,67.,64.),Extend);
            B.PlantAt(true,RightStep,FVector(-.41,1.,.55),W*(1.f-BlendKey(.57f,.73f)));
            FVector FreeFoot=FMath::Lerp(FootOnRoad,FVector(31.,53.,77.),StepOver);
            FreeFoot.Z+=18.f*FMath::Sin(PI*StepOver);
            B.PlantAt(false,FreeFoot,FVector(.21,1.,.693),W*(1.f-BlendKey(.714f,.838f)));
            const float Brace=BlendKey(.225f,.368f)*(1.f-BlendKey(.642f,.786f));
            const float ReachIn=BlendKey(.309f,.571f);
            B.ArmTarget(true,FMath::Lerp(FVector(-39.,28.,95.),FVector(-24.,49.,128.),ReachIn),
                FVector(-.86,-.04,-1.),Brace);
            B.Aim(TEXT("hand_r"),TEXT("middle_01_r"),FVector(.22,1.,-.08),Brace);
            const float Steady=BlendKey(.162f,.432f)*(1.f-BlendKey(.56f,.73f));
            B.ArmTarget(false,FMath::Lerp(FVector(39.,23.,96.),FVector(47.,42.,114.),ReachIn),
                FVector(.94,-.05,-1.),Steady);
            B.Aim(TEXT("hand_l"),TEXT("middle_01_l"),FVector(.18,.89,-.38),Steady);
            const bool Inside=Slide>.46f;
            if (Grasp>.001f)
            {
                FVector Palm=Inside?FVector(.899,-.141,-.32):FVector(-.23,1.,-.474);
                B.ArmTarget(!Inside,Pull-Palm*8.6,Inside?FVector(.45,-.752,-1.):FVector(-.8,-.322,-1.),Grasp);
                B.Aim(Inside?TEXT("hand_l"):TEXT("hand_r"),Inside?TEXT("middle_01_l"):TEXT("middle_01_r"),Palm,Grasp);
            }
        }
        if (bSportRim && Seat>.01f)
        {
            // One reaches first through the open driver's door. The free hand
            // follows as the latch engages. A 17 cm rim turns with the front rack.
            const float Ratio=1.f/FMath::Max(.8f,Scale);
            const FVector Hub(0.,43.1*Ratio,87.5+37.1*Ratio);
            const FVector Top(0.,.25825,.96596);
            const FVector Axis(0.,.96596,-.25825);
            const FVector SideAxis(-1.,0.,0.);
            for (int32 I=0;I<2;++I)
            {
                const bool R=I==1;
                const float Sign=R?1.f:-1.f;
                const float LowerLeg=Seat*(Slide<0.f ? 1.f : Smooth((Slide-(R?.618f:.758f))/.201f));
                const FVector Heel=FVector(R?-11.8:14.3,R?68.2:63.3,2.561)*Ratio+FVector(0.,0.,87.5);
                B.PlantAt(R,Heel,FVector(-.26*Sign,.43,1.),LowerLeg);
                B.Aim(R?TEXT("foot_r"):TEXT("foot_l"),R?TEXT("ball_r"):TEXT("ball_l"),FVector(.035*Sign,1.,.149),LowerLeg);
                const float Weight=Seat*(Slide<0.f?1.f:Smooth((Slide-(R?.725f:.942f))/(R?.147f:.058f)));
                if (Weight<.001f) continue;
                const float T=Sign*1.297f+Wheel*.882f;
                const FVector Radius=Top*FMath::Cos(T)+SideAxis*FMath::Sin(T);
                const FVector Across=(Top*FMath::Sin(T)-SideAxis*FMath::Cos(T))*Sign;
                const FVector GripPoint=Hub+Radius*(17.*Ratio);
                const FVector Palm=(Axis+Across*.121-Radius*.111).GetSafeNormal();
                const FVector Wrist=GripPoint+Radius*3.43-Palm*7.121;
                B.ArmTarget(R,Wrist,FVector(-Sign*.62,-.64,-1.),Weight);
                B.WorkHand(R,Palm,Across,-Radius,Weight);
            }
        }
        if (Tote>.002f && Seat<.01f && Slide<0.f)
        {
            // A little leg flex at the lowest reach keeps both feet planted.
            if (Pick>.001f)
            {
                B.Tilt(TEXT("spine_01"),FVector::ForwardVector,-21.f*Pick);
                B.Tilt(TEXT("spine_03"),FVector::ForwardVector,-16.f*Pick);
                B.Tilt(TEXT("spine_05"),FVector::ForwardVector,-9.f*Pick);
                B.Tilt(TEXT("spine_01"),FVector::UpVector,Pick*10.f);
                B.Tilt(TEXT("head"),FVector::ForwardVector,-10.f*Pick);
                B.ArmTarget(false,FVector(29.,16.,76.),FVector(.68,-.46,-.13),Pick);
            }
            B.Tilt(TEXT("spine_02"),FVector::ForwardVector,-6.83f*Offer);
            B.Tilt(TEXT("spine_03"),FVector::RightVector,1.85f*Tote);
            const float WaveT=Cycle*UE_TWO_PI;
            const float Pace=FMath::Sin(WaveT)*Mask*(5.28f+2.37f*Jog);
            FVector Aim=FVector(-35.41,12.51+Pace,95.81+FMath::Abs(Pace)*.231+.74*FMath::Sin(Elapsed*2.9));
            B.GripLoad(true,Aim,PackageTouch,FMath::Max(Pick,Offer),Tote);
        }
        if (BagLeft>.002f)
        {
            B.Tilt(TEXT("spine_02"),FVector::ForwardVector,-6.15f*MeetLeft);
            B.GripLoad(false,FVector(35.28,11.14,94.31),HookLeft,MeetLeft,BagLeft);
        }
        const float Meet=FMath::Max(Offer,MeetLeft);
        if (Meet>.003f) B.Tilt(TEXT("head"),FVector::ForwardVector,-16.4f*Meet);
        if (Greet>.001f && Tote<.1f)
        {
            B.Aim(TEXT("upperarm_r"),TEXT("lowerarm_r"),FVector(-.92,.49,-.04),Greet);
            B.Aim(TEXT("lowerarm_r"),TEXT("hand_r"),FVector(.43*FMath::Sin(Elapsed*11.),.31,.96),Greet);
        }
        if (Reach>.001f && (Handler<0.f || !Bank.bReady))
        {
            B.Aim(TEXT("upperarm_l"),TEXT("lowerarm_l"),FVector(.4,.79,-.35),Reach);
            B.Aim(TEXT("lowerarm_l"),TEXT("hand_l"),FVector(.05,.96,.16),Reach);
        }
        if (!Bank.bReady && Speech>=0 && Canopy<.01f && Carry<.01f)
        {
            const float Gesture=.55f+.32f*FMath::Sin(Speech*3.+Offset);
            B.Aim(TEXT("upperarm_l"),TEXT("lowerarm_l"),FVector(.3,.41,-.9),Gesture);
            B.Aim(TEXT("lowerarm_l"),TEXT("hand_l"),FVector(-.27,.82,.25+Gesture*.24),Gesture);
        }
        if (Serving>0.f && StreetRole>=6 && StreetRole<=8)
        {
            const float Bend=StreetRole==7?9.5f:StreetRole==8?6.12f:5.3f;
            const float Nod=FMath::Sin(Serving*2.12f+Offset);
            B.Tilt(TEXT("spine_03"),FVector::ForwardVector,-Bend+1.f*Nod);
            B.Tilt(TEXT("spine_05"),FVector::ForwardVector,-Bend*.38f);
            B.Tilt(TEXT("head"),FVector::ForwardVector,-(1.f-Words)*(7.f+3.77f*Nod)+Words*Bend*.8f);
            B.Tilt(TEXT("head"),FVector::UpVector,(1.f-Words)*FMath::Sin(Serving*2.213f)*6.f);
            B.ArmTarget(true,AtCounter[0],FVector(-.87,-.316,-1.),1.f);
            if (StreetRole!=8) B.ArmTarget(false,AtCounter[1],FVector(.92,-.236,-1.),1.f);
            if (StreetRole==8)
            {
                const FVector Shaft=SkimmerOrientation.RotateVector(FVector(0.,34.5,21.1).GetSafeNormal());
                const FVector Across=FQuat(Shaft,-.245).RotateVector(SkimmerOrientation.GetAxisX());
                B.HoldSkimmer(AtCounter[1],Across,Shaft);
                B.Aim(TEXT("hand_r"),TEXT("middle_01_r"),FVector(.28,1.,-.47),.98f);
            }
            else if (StreetRole==7)
            {
                B.WorkHand(false,FVector(-.156,1.,-.58),FVector(-1.,.193,.027),FVector(.03,-.088,-1.),1.f);
                B.Aim(TEXT("index_01_l"),TEXT("index_02_l"),FVector(.08,.49,-.87),1.f);
                B.Aim(TEXT("index_02_l"),TEXT("index_03_l"),FVector(.02,.14,-.94),1.f);
                B.Aim(TEXT("hand_r"),TEXT("middle_01_r"),FVector(.21,1.,-.41),1.f);
            }
            else
            {
                B.WorkHand(true,FVector(.43,1.,-.53),FVector(.15,.03,1.),FVector(1.,.23,-.46),1.f);
                B.WorkHand(false,FVector(-.43,1.,-.24),FVector(.02,.04,1.),FVector(-1.,.42,-.34),1.f);
            }
        }
        if (Carry>.001f)
        {
            B.Tilt(TEXT("spine_03"),FVector::ForwardVector,-Carry*4.08f);
            B.ShoulderGrip(Carry);
            if (Tote>.99f && Offer>.56f)
                B.GripLoad(true,FVector(-42.,13.,95.),PackageTouch,Offer,Tote);
        }
        else if (Canopy>.001f)
        {
            const float H=FMath::Max(Canopy,Carry);
            const float Sway=FMath::Sin(Cycle*2.f*PI+Offset*4.31f);
            B.ArmTarget(false,FVector(22.45+1.63*Sway,21.63+1.24*Sway,132.+2.7*Sway),FVector(.514,-.147,-1.),H);
            B.WorkHand(false,FVector(-.37,1.,.14),FVector(.014,.051,1.),FVector(-.98,-.137,.004),H);
        }
        Out.Pose.NormalizeRotations();
        return true;
    }
};
}

FVector ASCRider::SolePoint(bool Right) const
{
    FVector Hit;
    SCMotion::SoleSupport(Style,Right,GetMesh()->GetSocketTransform(Right?TEXT("foot_r"):TEXT("foot_l")),
        GetMesh()->GetSocketTransform(Right?TEXT("ball_r"):TEXT("ball_l")),&Hit);
    return Hit;
}
void USCLocomotion::NativeInitializeAnimation()
{
    Super::NativeInitializeAnimation();
    if (!GetWorld() || !GetWorld()->IsGameWorld()) return;
    if (!SCMotion::Bank.bReady)
    {
        static bool Tried=false;
        if (!Tried)
        {
            Tried=true;
            if (!SCMotion::Bank.Read())
                UE_LOG(LogTemp,Error,TEXT("SC motion data failed validation. Check the location and version of StreetMotion.scmotion."));
        }
    }
    const TCHAR* Paths[]={TEXT("MM_Idle"),TEXT("Walk/MF_Unarmed_Walk_Fwd"),TEXT("Jog/MF_Unarmed_Jog_Fwd"),
        TEXT("Jump/MM_Jump"),TEXT("Jump/MM_Fall_Loop"),TEXT("Jump/MM_Land")};
    Takes.Reset();
    for (const TCHAR* P:Paths)
    {
        const FString Full=FString(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/"))+P+TEXT(".")+FPaths::GetCleanFilename(P);
        UAnimSequence* Take=LoadObject<UAnimSequence>(nullptr,*Full);
        if (!Take) UE_LOG(LogTemp,Error,TEXT("SC cannot load motion %s"),*Full);
        Takes.Add(Take);
    }
    if (!SCMotion::bExtracted && Takes[1] && Takes[2])
    {
        SCMotion::Analyse(Takes[1].Get(),SCMotion::GSteps[0],164.f);
        SCMotion::Analyse(Takes[2].Get(),SCMotion::GSteps[1],464.f);
        SCMotion::bExtracted=true;
    }
}
FAnimInstanceProxy* USCLocomotion::CreateAnimInstanceProxy() { return new SCMotion::FProxy(this); }
void USCLocomotion::DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) { delete static_cast<SCMotion::FProxy*>(Proxy); }

