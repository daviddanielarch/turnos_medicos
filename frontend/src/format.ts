// How dates and names from the backend are shown

const MONTHS = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"];
const WEEKDAYS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
const DAY_MS = 24 * 60 * 60 * 1000;

/** An appointment's date split into the pieces its date badge shows */
export interface AppointmentDate {
    month: string;
    day: number;
    weekday: string;
    time: string;
    relative: string;
}

const pad = (value: number) => value.toString().padStart(2, "0");

const startOfDay = (date: Date) => new Date(date.getFullYear(), date.getMonth(), date.getDate());

// Whole calendar days, so 23:30 tonight is "hoy" however late it is now
const daysBetween = (from: Date, to: Date) => Math.round((startOfDay(to).getTime() - startOfDay(from).getTime()) / DAY_MS);

function relativeDay(days: number): string {
    if (days < 0) return "ya pasó";
    if (days === 0) return "hoy";
    if (days === 1) return "mañana";
    return `en ${days} días`;
}

export function appointmentDate(isoDate: string, now: Date = new Date()): AppointmentDate {
    const date = new Date(isoDate);
    return {
        month: MONTHS[date.getMonth()],
        day: date.getDate(),
        weekday: WEEKDAYS[date.getDay()],
        time: `${pad(date.getHours())}:${pad(date.getMinutes())}`,
        relative: relativeDay(daysBetween(now, date)),
    };
}

const CONNECTORS = new Set(["a", "con", "de", "del", "e", "el", "en", "la", "las", "los", "y"]);
const WORD = /\p{L}+/gu;

/** Allende sends names in capitals; show them in title case instead */
export function prettify(text: string): string {
    if (text !== text.toUpperCase()) return text;

    let isFirstWord = true;
    return text.toLowerCase().replace(WORD, (word) => {
        const keepLower = !isFirstWord && CONNECTORS.has(word);
        isFirstWord = false;
        return keepLower ? word : word.charAt(0).toUpperCase() + word.slice(1);
    });
}

/** "María González" → "MG", for avatars */
export function initials(name: string): string {
    const [first = "", ...rest] = name.match(WORD) ?? [];
    const last = rest.at(-1) ?? "";
    return (first.charAt(0) + last.charAt(0)).toUpperCase();
}

/** "30123456" → "30.123.456"; anything that is not only digits is shown as is */
export function formatDocId(docid: string): string {
    return /^\d+$/.test(docid) ? docid.replace(/\B(?=(\d{3})+$)/g, ".") : docid;
}
