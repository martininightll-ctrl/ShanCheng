// Included only by SCMotion.cpp, in SCMotion after FStride and MatchPlant.
// All data is immutable after game-thread initialisation. Samples are in the
// local (parent) space of the actual Manny Simple reference skeleton.
enum class ERecord : int32
{
    Shift, Think, Listen, Explain, Discuss, Shrug, Wait, Ready,
    StepA, StepB, StepC, Brisk, Jog, Rise, Descent, Sprint,
    Dance, Interact, PickUp, SitDown, Sitting, StandUp, Chat, Folded,
    Relax, Formal, Carrying, Count
};
struct FCaptureTake
{
    static constexpr int32 Bones=89;
    static constexpr int32 Channels=7+4*Bones;
    int32 Count=0;
    float Seconds=1.f, Distance=0.f;
    TArray<float> Data;
    FORCEINLINE const float* Row(int32 I) const {return &Data[I*Channels];}
    void Pose(FCompactPose& P,float Time,float Amount,bool Upper=false,bool NoHead=false) const
    {
        if (Amount<.001f || !Count) return;
        const float Frame=FMath::Clamp(Time,0.f,1.f)*(Count-1);
        const int32 I=FMath::Min(Count-2,FMath::FloorToInt(Frame));
        const float Frac=Frame-I;
        const float* A=Row(I);const float* B=Row(I+1);
        const TArray<FBoneIndexType>& Remap=P.GetBoneContainer().GetBoneIndicesArray();
        const bool Full=Amount>=.9998f;
        for (int32 J=1;J<P.GetNumBones();++J)
        {
            const int32 S=Remap[J];
            if (S>79 || S<=0) continue;
            if (Upper && (S<2 || S>63)) continue;
            if (NoHead && S>=7 && S<=9) continue;
            FTransform& Part=P[FCompactPoseBoneIndex(J)];
            if (S==1)
            {
                FVector Pelvis(FMath::Lerp(A[4],B[4],Frac),FMath::Lerp(A[5],B[5],Frac),FMath::Lerp(A[6],B[6],Frac));
                Part.SetTranslation(Full?Pelvis:FMath::Lerp(Part.GetLocation(),Pelvis,Amount));
            }
            const int32 K=7+4*S;
            FQuat QA(A[K],A[K+1],A[K+2],A[K+3]);
            FQuat QB(B[K],B[K+1],B[K+2],B[K+3]);
            FQuat QR=FQuat::FastLerp(QA,QB,Frac).GetNormalized();
            if (!Full)
            {
                float Weight=Amount;
                if (Upper && S<7) Weight*=.77f;
                QR=FQuat::FastLerp(Part.GetRotation(),QR,Weight).GetNormalized();
            }
            Part.SetRotation(QR);
        }
    }
    float FindPhase(const FVector4f& Curr,float Preferred) const
    {
        float Best=BIG_NUMBER; int32 Out=0;
        for (int32 I=0;I<Count-1;++I)
        {
            const float* A=Row(I);
            const float F=I/(float)(Count-1);
            const FVector4f Err=FVector4f(A[0],A[1],A[2],A[3])-Curr;
            const float Score=Err.X*Err.X+Err.Z*Err.Z+2.91f*(Err.Y*Err.Y+Err.W*Err.W)+
                22.f*(1.f-FMath::Cos(2.f*PI*(F-Preferred)));
            if (Score<Best) {Best=Score; Out=I;}
        }
        return Out/(float)(Count-1);
    }
};
struct FRecorded
{
    FCaptureTake Tracks[(int32)ERecord::Count];
    bool bReady=false;
    const FCaptureTake& Get(ERecord Which) const { return Tracks[(int32)Which]; }
    void Loop(FCompactPose& P,ERecord Which,float Sec,float Weight=1.f,bool Upper=false,bool NoHead=false) const
    {
        if (Weight>.001f)
        {
            const auto& Take=Get(Which);
            Take.Pose(P,Phase(Sec/Take.Seconds),Weight,Upper,NoHead);
        }
    }
    bool Read()
    {
        static_assert(FCaptureTake::Bones>=79);
        TArray<uint8> Buffer;
        FString Path=FPaths::ProjectContentDir()/TEXT("SCData/StreetMotion.scmotion");
        if (!FFileHelper::LoadFileToArray(Buffer,*Path) || Buffer.Num()<16) return false;
        int32 Header[4];
        FMemory::Memcpy(Header,Buffer.GetData(),16);
        if (Header[0]!=0x314d4353 || Header[1]!=1 || Header[2]!=(int32)ERecord::Count || Header[3]!=FCaptureTake::Bones)
        {
            UE_LOG(LogTemp,Error,TEXT("SC take header mismatch %d %d"),Header[2],Header[3]);return false;
        }
        int32 At=16;
        for (int32 I=0;I<Header[2];++I)
        {
            if (At+48>Buffer.Num()) return false;
            int32 Label;auto& T=Tracks[I];
            FMemory::Memcpy(&Label,&Buffer[At],4);
            FMemory::Memcpy(&T.Count,&Buffer[At+4],4);
            FMemory::Memcpy(&T.Seconds,&Buffer[At+8],4);
            FMemory::Memcpy(&T.Distance,&Buffer[At+12],4);
            At+=48;
            if (Label!=I || T.Count<2 || T.Count>4096 || !FMath::IsFinite(T.Seconds) || T.Seconds<.001f) return false;
            const int32 N=T.Count*FCaptureTake::Channels;
            if (At+N*4>Buffer.Num()) return false;
            T.Data.SetNumUninitialized(N);
            FMemory::Memcpy(T.Data.GetData(),&Buffer[At],N*4);
            for (float F:T.Data) if (!FMath::IsFinite(F) || FMath::Abs(F)>500.f) return false;
            At+=N*4;
        }
        if (At!=Buffer.Num()) return false;
        UE_LOG(LogTemp,Display,TEXT("SC motion bank loaded %d takes / %d bones / %d bytes"),Header[2],Header[3],At);
        bReady=true;
        return true;
    }
};
static FRecorded Bank;

