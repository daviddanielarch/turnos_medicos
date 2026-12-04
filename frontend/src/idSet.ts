// Copies of a set of ids with one id added or removed, for React state

export const withId = (ids: Set<number>, id: number) => new Set(ids).add(id);

export function withoutId(ids: Set<number>, id: number): Set<number> {
    const next = new Set(ids);
    next.delete(id);
    return next;
}
