export interface MacrosFoodErrorOptions {
  statusCode?: number
  errorCode?: string
  body?: unknown
  headers?: Record<string, string>
  cause?: unknown
}

export class MacrosFoodError extends Error {
  readonly statusCode: number | undefined
  readonly errorCode: string | undefined
  readonly body: unknown
  readonly headers: Record<string, string>

  constructor(message: string, options: MacrosFoodErrorOptions = {}) {
    super(message, options.cause !== undefined ? { cause: options.cause } : undefined)
    this.name = new.target.name
    this.statusCode = options.statusCode
    this.errorCode = options.errorCode
    this.body = options.body
    this.headers = options.headers ?? {}
  }
}

export class BadRequestError extends MacrosFoodError {}

export class AuthenticationError extends MacrosFoodError {}

export class NotFoundError extends MacrosFoodError {}

export class ConflictError extends MacrosFoodError {}

export interface RateLimitErrorOptions extends MacrosFoodErrorOptions {
  retryAfter?: number
  limitRpm?: number
  dailyLimit?: number
  resetsAtUtc?: string
}

export class RateLimitError extends MacrosFoodError {
  readonly retryAfter: number | undefined
  readonly limitRpm: number | undefined
  readonly dailyLimit: number | undefined
  readonly resetsAtUtc: string | undefined

  constructor(message: string, options: RateLimitErrorOptions = {}) {
    super(message, { ...options, statusCode: options.statusCode ?? 429 })
    this.retryAfter = options.retryAfter
    this.limitRpm = options.limitRpm
    this.dailyLimit = options.dailyLimit
    this.resetsAtUtc = options.resetsAtUtc
  }
}
