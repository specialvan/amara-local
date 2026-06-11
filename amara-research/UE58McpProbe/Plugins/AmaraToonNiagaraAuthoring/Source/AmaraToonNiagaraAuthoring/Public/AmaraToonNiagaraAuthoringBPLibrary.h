#pragma once

#include "Kismet/BlueprintFunctionLibrary.h"
#include "AmaraToonNiagaraAuthoringBPLibrary.generated.h"

class UNiagaraEmitter;
class UNiagaraSystem;
class UNiagaraDataChannelAsset;

UCLASS()
class AMARATOONNIAGARAAUTHORING_API UAmaraToonNiagaraAuthoringBPLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "Amara|Toon|Niagara")
    static FString AddEmitterToSystemJson(
        UNiagaraSystem* System,
        UNiagaraEmitter* Emitter,
        const FString& EmitterName,
        bool bCreateCopy = true,
        bool bCompile = true
    );

    UFUNCTION(BlueprintCallable, Category = "Amara|Toon|Niagara", meta = (WorldContext = "WorldContextObject"))
    static FString ProbeNdcRawChannelWriterRouteJson(
        const UObject* WorldContextObject,
        const UNiagaraDataChannelAsset* Channel,
        int32 Count,
        bool bAttemptWriter,
        bool bVisibleToGame,
        bool bVisibleToCPU,
        bool bVisibleToGPU,
        const FString& DebugSource
    );
};
