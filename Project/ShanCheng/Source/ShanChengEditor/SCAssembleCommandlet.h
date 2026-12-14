#pragma once
#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "SCAssembleCommandlet.generated.h"

/** Rebuild the measured site from its local authoring files. Never required to play. */
UCLASS()
class USCAssembleCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    USCAssembleCommandlet();
    virtual int32 Main(const FString& Params) override;
};
