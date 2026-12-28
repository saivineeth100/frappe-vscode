// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

export {
    IBaseSettings,
    IInitOptions,
    IResolvedPythonEnvironment,
    IServerInfo,
    ToolConfig,
    ToolDefinition,
    ToolSettings,
} from './types';
export { registerLogger, traceError, traceInfo, traceLog, traceVerbose, traceWarn } from './logging';
export {
    createLanguageStatusItem,
    createOutputChannel,
    createStatusBarItem,
    getConfiguration,
    getWorkspaceFolder,
    getWorkspaceFolders,
    isVirtualWorkspace,
    onDidChangeActiveTextEditor,
    onDidChangeConfiguration,
    registerCommand,
} from './vscodeapi';
export { getDocumentSelector, getInterpreterFromSetting, getLSClientTraceLevel, getProjectRoot } from './utilities';
export { loadServerDefaults, resolveExtensionRoot } from './setup';
export { registerLanguageStatusItem, updateStatus } from './status';
export { getEnvFileVars } from './envFile';
export {
    checkIfConfigurationChanged,
    expandTilde,
    getExtensionSettings,
    getGlobalSettings,
    getWorkspaceSettings,
    resolvePathSetting,
    resolveVariables,
} from './settings';
export { IInterpreterDetails, IPythonApi, PythonEnvironmentsProvider } from './python';
export {
    ClientSetupContext,
    createServer,
    CreateServerOptions,
    getServerCwd,
    restartServer,
    RestartServerOptions,
    RestartServerResult,
    ServerLaunchContext,
    ToolLifecycleHooks,
} from './server';
export {
    AcquireSessionResult,
    buildSiteKey,
    HostSessionSnapshot,
    isIgnoredWatchPath,
    MAX_RESIDENT_ENGINES_PER_HOST,
    normalizeCanonicalRoot,
    SessionDescriptor,
    SessionManager,
    SessionMode,
    SiteSelectionState,
    SiteSwitchResult,
    WatcherBatcher,
    WatcherBatcherOptions,
} from './session';
export {
    BenchDetectedDto,
    EditorContextChangedDto,
    isGenerationCurrent,
    McpReadyDto,
    PagedResponse,
    ProtocolClient,
    ProtocolRequestOptions,
    ProtocolResult,
    ProtocolTransport,
    validateBenchDetectedPayload,
    validateEditorContextChangedPayload,
    validateMcpReadyPayload,
    validatePagedResponse,
} from './protocol';
export {
    ApprovalContextFact,
    ApprovalDialogAction,
    ApprovalDialogHandle,
    ApprovalErrorOptions,
    ApprovalExtraAction,
    ApprovalInputField,
    ApprovalInputKind,
    ApprovalInputOption,
    ApprovalPreviewItem,
    ApprovalProgressOptions,
    ApprovalResultOptions,
    openApprovalDialog,
    requestThemedApproval,
    ThemedApprovalOptions,
} from './approvalPrompt';
