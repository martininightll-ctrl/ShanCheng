#pragma once

namespace SCNight
{
enum class Beat : uint8 {Off, Ring, Call, Office, Eleven, Plaza, River, Quay, LastCall, Finale, Rewind, End};
struct Story
{
    Beat Phase=Beat::Off;
    bool Active() const {return Phase!=Beat::Off;}
    bool Running() const {return Phase==Beat::Office || Phase==Beat::Plaza || Phase==Beat::Quay;}
    ASCRider* Unit=nullptr;
    UPointLightComponent* Eye=nullptr;
    FVector Back=FVector::ZeroVector,Bot=FVector::ZeroVector,Beacon=FVector::ZeroVector,Decoy=FVector::ZeroVector;
    FVector Start=FVector::ZeroVector;
    TArray<FVector> Course,Trail;
    TArray<int32> Lines;
    FString Sub,Speaker;
    float Facing=0.f,BackAngle=0.f,ViewYaw=0.f,ViewPitch=0.f,ViewZoom=1.f;
    int32 Hour=0,Climate=0;
    bool Hidden=false,Help=false,Paused=false,Ready=false,bWon=false,bReplayed=false,bWarned=false;
    bool bFlip=false,bPulse=false,bShout=false,bStation=false,bWarnedClose=false,bCaughtOnce=false;
    int32 Stage=0,Index=0,Shot=-1,Retry=0,Ending=-1,VO=-1,Serial=0,Used=0,ReplayCount=0;
    int32 LastSecond=0,Memory=0;
    float Time=0.f,Seconds=0.f,Wait=0.f,SpeakLeft=0.f,After=0.f;
    float Gap=0.f,Lead=0.f,Speed=0.f,Stride=0.f,Cool=0.f,Lock=0.f,TurnHold=0.f;
    float Brink=0.f,Near=0.f,Siren=0.f,Progress=0.f,FinalCount=10.f,Range=0.f,Card=0.f;
    bool bRear=false,bWrote=false;
};
}
