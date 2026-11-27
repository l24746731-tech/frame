# Execution Recovery Report — Phase 6

## Recovery States

| State | Description |
|-------|-------------|
| NOT_STARTED | Operation not yet begun |
| READY | Ready to execute |
| RUNNING | Currently executing |
| COMPLETED | Successfully completed |
| FAILED | Failed with error |
| RETRYING | Being retried |
| CANCELLED | Cancelled by user |
| WAITING_FOR_APPROVAL | Awaiting user approval |
| NEEDS_REVIEW | Requires manual review |

## Recovery Mechanisms

1. **Preserve completed stages**: Do not rerun completed work
2. **Detect incomplete artifacts**: Check file integrity before marking complete
3. **Controlled retries**: Retry failed operations with exponential backoff
4. **Application disconnection**: Detect and recover from Resolve/FFmpeg crashes
5. **Timeout handling**: Cancel operations exceeding timeout
6. **Artifact preservation**: Never delete valid user data during recovery

## Safety Guarantees

- Incomplete renders are never marked successful
- Valid outputs are preserved during recovery
- Failed operations are logged with full error context
- User data is never deleted during recovery
