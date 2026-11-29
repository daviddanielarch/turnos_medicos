import { TIMEFRAME_OPTIONS } from "../config";

interface Props {
    value: string;
    onChange: (value: string) => void;
}

/** How far ahead a search looks, as a segmented control */
export default function TimeframePicker({ value, onChange }: Props) {
    return (
        <div className="segmented" role="radiogroup" aria-label="Plazo">
            {TIMEFRAME_OPTIONS.map((option) => (
                <button
                    key={option.value}
                    type="button"
                    role="radio"
                    className="segment"
                    aria-checked={option.value === value}
                    onClick={() => onChange(option.value)}
                >
                    {option.label}
                </button>
            ))}
        </div>
    );
}
