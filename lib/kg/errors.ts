export const PYTHON_ERROR_CODES = [
  "conversation_expired",
  "conversation_scope_mismatch",
  "invalid_scope",
  "cross_house_reference",
  "invalid_selection",
  "invalid_request",
] as const;

export type PythonErrorCode = (typeof PYTHON_ERROR_CODES)[number];

export type KgErrorCode =
  | "unavailable"
  | "contract_mismatch"
  | "translation_failed"
  | PythonErrorCode;

export class KgError extends Error {
  readonly code: KgErrorCode;
  readonly retryable: boolean;

  constructor(
    code: KgErrorCode,
    options?: { message?: string; retryable?: boolean; cause?: unknown },
  ) {
    super(options?.message ?? code, { cause: options?.cause });
    this.name = "KgError";
    this.code = code;
    this.retryable =
      options?.retryable ?? (code === "unavailable" || code === "translation_failed");
  }
}

export function isKgError(error: unknown): error is KgError {
  return error instanceof KgError;
}

export function isPythonErrorCode(value: unknown): value is PythonErrorCode {
  return (
    typeof value === "string" &&
    (PYTHON_ERROR_CODES as readonly string[]).includes(value)
  );
}
