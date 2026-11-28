export const COLORS = {
    PRIMARY: '#959de1'
} as const;

export interface TimeframeOption {
    value: string;
    label: string;
}

// How far ahead an appointment may be for the search to report it
export const TIMEFRAME_OPTIONS: TimeframeOption[] = [
    { value: "anytime", label: "Cualquier momento" },
    { value: "1 week", label: "1 semana" },
    { value: "2 weeks", label: "2 semanas" },
    { value: "3 weeks", label: "3 semanas" },
];

export const timeframeLabel = (value: string) =>
    TIMEFRAME_OPTIONS.find((option) => option.value === value)?.label ?? value; 