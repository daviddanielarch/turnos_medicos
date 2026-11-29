interface Props {
    label: string;
    selected: boolean;
    onSelect: () => void;
}

/** One row of a `.radio-list` */
export default function RadioOption({ label, selected, onSelect }: Props) {
    return (
        <button
            type="button"
            role="radio"
            aria-checked={selected}
            className={`radio-option${selected ? " radio-option-selected" : ""}`}
            onClick={onSelect}
        >
            <span className="radio-dot" aria-hidden="true" />
            {label}
        </button>
    );
}
