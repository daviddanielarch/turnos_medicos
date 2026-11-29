import { Circle, CircleDot } from "lucide-react";

interface Props {
    label: string;
    selected: boolean;
    onSelect: () => void;
}

export default function RadioOption({ label, selected, onSelect }: Props) {
    return (
        <button
            type="button"
            role="radio"
            aria-checked={selected}
            className={`radio-option${selected ? " radio-option-selected" : ""}`}
            onClick={onSelect}
        >
            {selected ? <CircleDot size={20} color="var(--primary)" /> : <Circle size={20} color="var(--text-faint)" />}
            {label}
        </button>
    );
}
