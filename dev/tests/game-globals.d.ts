/** The game's script engine provides console; the @minecraft typings do not declare it. */
declare const console: { log(...data: unknown[]): void; info(...data: unknown[]): void; warn(...data: unknown[]): void; error(...data: unknown[]): void };
