#pragma once
#include "CoreMinimal.h"

// Capture the presented game window, not the editor, desktop or a scene replay.
// The RHI fence is retired on the render thread before Submit on the video thread.
class FSCLiveDX final
{
    struct FState;
    TUniquePtr<FState> Impl;
public:
    FSCLiveDX();
    ~FSCLiveDX();
    bool Submit(void* Device,void* Texture,FIntPoint Size,int32 Number);
    bool Start(const FString& Prefix,const FString& Mux);
    bool Finish();
};
