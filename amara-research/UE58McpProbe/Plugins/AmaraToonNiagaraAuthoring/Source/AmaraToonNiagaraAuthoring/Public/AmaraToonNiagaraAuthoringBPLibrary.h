#pragma once

#include "Kismet/BlueprintFunctionLibrary.h"
#include "AmaraToonNiagaraAuthoringBPLibrary.generated.h"

class UNiagaraEmitter;
class UNiagaraSystem;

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
};
