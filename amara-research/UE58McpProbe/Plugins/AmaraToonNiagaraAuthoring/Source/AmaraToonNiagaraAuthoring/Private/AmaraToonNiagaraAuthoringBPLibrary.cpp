#include "AmaraToonNiagaraAuthoringBPLibrary.h"

#include "Dom/JsonObject.h"
#include "NiagaraEditorUtilities.h"
#include "NiagaraDataChannelAccessor.h"
#include "NiagaraDataChannelAsset.h"
#include "NiagaraDataChannelFunctionLibrary.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraSystem.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "UObject/Package.h"

namespace
{
FString SerializeResult(const TSharedRef<FJsonObject>& Result)
{
    FString Output;
    const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
    FJsonSerializer::Serialize(Result, Writer);
    return Output;
}

TSharedRef<FJsonObject> MakeBaseResult(UNiagaraSystem* System, UNiagaraEmitter* Emitter)
{
    TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    Result->SetBoolField(TEXT("ok"), false);
    Result->SetStringField(TEXT("system_path"), System ? System->GetPathName() : FString());
    Result->SetStringField(TEXT("emitter_path"), Emitter ? Emitter->GetPathName() : FString());
    Result->SetNumberField(TEXT("emitter_count_before"), System ? System->GetNumEmitters() : -1);
    Result->SetNumberField(TEXT("emitter_count_after"), System ? System->GetNumEmitters() : -1);
    Result->SetStringField(TEXT("added_handle_guid"), FString());
    Result->SetStringField(TEXT("added_handle_name"), FString());
    Result->SetStringField(TEXT("emitter_version_guid"), FString());
    Result->SetBoolField(TEXT("compile_requested"), false);
    Result->SetBoolField(TEXT("compile_waited"), false);
    Result->SetBoolField(TEXT("is_ready_to_run_after"), false);
    Result->SetStringField(TEXT("error"), FString());
    return Result;
}
}

FString UAmaraToonNiagaraAuthoringBPLibrary::AddEmitterToSystemJson(
    UNiagaraSystem* System,
    UNiagaraEmitter* Emitter,
    const FString& EmitterName,
    bool bCreateCopy,
    bool bCompile
)
{
    TSharedRef<FJsonObject> Result = MakeBaseResult(System, Emitter);

    if (!System)
    {
        Result->SetStringField(TEXT("error"), TEXT("System is null."));
        return SerializeResult(Result);
    }
    if (!Emitter)
    {
        Result->SetStringField(TEXT("error"), TEXT("Emitter is null."));
        return SerializeResult(Result);
    }

    const int32 Before = System->GetNumEmitters();
    const FGuid VersionGuid = Emitter->GetExposedVersion().VersionGuid;
    Result->SetNumberField(TEXT("emitter_count_before"), Before);
    Result->SetStringField(TEXT("emitter_version_guid"), VersionGuid.ToString(EGuidFormats::DigitsWithHyphens));

    System->Modify();
    const FGuid HandleGuid = FNiagaraEditorUtilities::AddEmitterToSystem(*System, *Emitter, VersionGuid, bCreateCopy);

    FString AddedName;
    for (FNiagaraEmitterHandle& Handle : System->GetEmitterHandles())
    {
        if (Handle.GetId() == HandleGuid)
        {
            if (!EmitterName.IsEmpty())
            {
                Handle.SetName(FName(*EmitterName), *System);
            }
            AddedName = Handle.GetName().ToString();
            break;
        }
    }

    if (bCompile)
    {
        const bool bCompileRequested = System->RequestCompile(false);
        Result->SetBoolField(TEXT("compile_requested"), bCompileRequested);
        System->WaitForCompilationComplete(false, false);
        Result->SetBoolField(TEXT("compile_waited"), true);
    }

    System->MarkPackageDirty();
    if (UPackage* Package = System->GetOutermost())
    {
        Package->SetDirtyFlag(true);
    }

    const int32 After = System->GetNumEmitters();
    Result->SetBoolField(TEXT("ok"), After > Before && HandleGuid.IsValid());
    Result->SetNumberField(TEXT("emitter_count_after"), After);
    Result->SetStringField(TEXT("added_handle_guid"), HandleGuid.ToString(EGuidFormats::DigitsWithHyphens));
    Result->SetStringField(TEXT("added_handle_name"), AddedName);
    Result->SetBoolField(TEXT("is_ready_to_run_after"), System->IsReadyToRun());
    if (!(After > Before && HandleGuid.IsValid()))
    {
        Result->SetStringField(TEXT("error"), TEXT("AddEmitterToSystem did not increase the emitter count or returned an invalid handle."));
    }
    return SerializeResult(Result);
}

FString UAmaraToonNiagaraAuthoringBPLibrary::ProbeNdcRawChannelWriterRouteJson(
    const UObject* WorldContextObject,
    const UNiagaraDataChannelAsset* Channel,
    int32 Count,
    bool bAttemptWriter,
    bool bVisibleToGame,
    bool bVisibleToCPU,
    bool bVisibleToGPU,
    const FString& DebugSource
)
{
    TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
    Result->SetBoolField(TEXT("ok"), false);
    Result->SetStringField(TEXT("helper_function"), TEXT("ProbeNdcRawChannelWriterRouteJson"));
    Result->SetStringField(TEXT("recommended_route_id"), TEXT("cpp_raw_channel_create_writer"));
    Result->SetStringField(TEXT("channel_asset_path"), Channel ? Channel->GetPathName() : FString());
    Result->SetNumberField(TEXT("writer_count_requested"), Count);
    Result->SetBoolField(TEXT("writer_attempted"), false);
    Result->SetBoolField(TEXT("writer_created"), false);
    Result->SetNumberField(TEXT("writer_num"), -1);
    Result->SetBoolField(TEXT("runtime_payload_write_attempted"), false);
    Result->SetBoolField(TEXT("runtime_payload_write_succeeded"), false);
    Result->SetBoolField(TEXT("runtime_data_channel_receipt"), false);
    Result->SetStringField(TEXT("error"), FString());

    const UNiagaraDataChannel* RawChannel = Channel ? Channel->Get() : nullptr;
    Result->SetBoolField(TEXT("raw_channel_available"), RawChannel != nullptr);

    if (!WorldContextObject)
    {
        Result->SetStringField(TEXT("error"), TEXT("WorldContextObject is null."));
        return SerializeResult(Result);
    }
    if (!Channel)
    {
        Result->SetStringField(TEXT("error"), TEXT("Niagara Data Channel asset is null."));
        return SerializeResult(Result);
    }
    if (!RawChannel)
    {
        Result->SetStringField(TEXT("error"), TEXT("Niagara Data Channel asset did not return a raw channel."));
        return SerializeResult(Result);
    }
    if (!bAttemptWriter)
    {
        Result->SetBoolField(TEXT("ok"), true);
        return SerializeResult(Result);
    }
    if (Count <= 0)
    {
        Result->SetStringField(TEXT("error"), TEXT("Count must be greater than zero before attempting writer allocation."));
        return SerializeResult(Result);
    }

    FNiagaraDataChannelSearchParameters SearchParams;
    UNiagaraDataChannelWriter* Writer = UNiagaraDataChannelLibrary::CreateDataChannelWriter(
        WorldContextObject,
        RawChannel,
        SearchParams,
        Count,
        bVisibleToGame,
        bVisibleToCPU,
        bVisibleToGPU,
        DebugSource
    );
    Result->SetBoolField(TEXT("writer_attempted"), true);
    Result->SetBoolField(TEXT("writer_created"), Writer != nullptr);
    Result->SetNumberField(TEXT("writer_num"), Writer ? Writer->Num() : -1);
    Result->SetBoolField(TEXT("ok"), Writer != nullptr);
    if (!Writer)
    {
        Result->SetStringField(TEXT("error"), TEXT("CreateDataChannelWriter returned null."));
    }
    return SerializeResult(Result);
}
