export function createCurrentTimeTool() {
  return {
    name: "get_current_time",
    description: "Return the current local date and time.",
    sideEffect: false,
    schema: {
      description: "No arguments.",
      properties: {}
    },
    execute(_args, context) {
      const now = context.now();
      return {
        ok: true,
        result: {
          iso: now.toISOString(),
          unixMs: now.getTime()
        }
      };
    }
  };
}
