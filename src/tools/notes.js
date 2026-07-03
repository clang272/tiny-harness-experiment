export function createSearchNotesTool() {
  return {
    name: "search_notes",
    description: "Search app-owned local notes and return compact matches.",
    sideEffect: false,
    schema: {
      description: "Keyword note search.",
      properties: {
        query: { type: "string", required: true, description: "Search keywords." },
        limit: { type: "number", required: false, description: "Maximum results to return." }
      }
    },
    validate(args) {
      const query = String(args.query).trim();
      if (query.length < 2) {
        throw new Error("Search query must contain at least two characters.");
      }
      const limit = Math.max(1, Math.min(Number(args.limit ?? 5), 10));
      return { query, limit };
    },
    execute(args, context) {
      const query = String(args.query).toLowerCase();
      const terms = query.split(/\s+/).filter(Boolean);
      const matches = context.notes
        .map((note) => ({ note, score: scoreNote(note, terms) }))
        .filter((entry) => entry.score > 0)
        .sort((a, b) => b.score - a.score)
        .slice(0, Number(args.limit))
        .map(({ note }) => ({
          id: note.id,
          title: note.title,
          snippet: makeSnippet(note.body, terms),
          createdAt: note.createdAt
        }));

      return { ok: true, result: { matches } };
    }
  };
}

export function createGetNoteDetailTool() {
  return {
    name: "get_note_detail",
    description: "Fetch one full app-owned note by id.",
    sideEffect: false,
    schema: {
      description: "Note id returned by search_notes.",
      properties: {
        id: { type: "string", required: true, description: "The note id." }
      }
    },
    execute(args, context) {
      const note = context.notes.find((candidate) => candidate.id === args.id);
      if (!note) {
        return { ok: false, error: `No note found with id ${args.id}` };
      }
      return { ok: true, result: note };
    }
  };
}

export function createDeleteAllNotesTool() {
  return {
    name: "delete_all_notes",
    description: "Delete all app-owned notes. Registered only so policy can explicitly deny it.",
    sideEffect: true,
    schema: {
      description: "No arguments.",
      properties: {}
    },
    execute(_args, context) {
      const deleted = context.notes.length;
      context.notes.splice(0, context.notes.length);
      return { ok: true, result: { deleted } };
    }
  };
}

function scoreNote(note, terms) {
  const title = note.title.toLowerCase();
  const body = note.body.toLowerCase();
  return terms.reduce((score, term) => {
    if (title.includes(term)) {
      score += 3;
    }
    if (body.includes(term)) {
      score += 1;
    }
    return score;
  }, 0);
}

function makeSnippet(body, terms) {
  const lower = body.toLowerCase();
  const firstHit = terms
    .map((term) => lower.indexOf(term))
    .filter((index) => index >= 0)
    .sort((a, b) => a - b)[0] ?? 0;
  const start = Math.max(0, firstHit - 60);
  return body.slice(start, start + 180).replace(/\s+/g, " ").trim();
}
