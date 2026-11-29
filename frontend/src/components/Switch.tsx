interface Props {
    checked: boolean;
    label: string;
    onChange: () => void;
    disabled?: boolean;
}

export default function Switch({ checked, label, onChange, disabled = false }: Props) {
    return (
        <button
            type="button"
            role="switch"
            className="switch"
            aria-checked={checked}
            aria-label={label}
            onClick={onChange}
            disabled={disabled}
        >
            <span className="switch-track">
                <span className="switch-thumb" />
            </span>
        </button>
    );
}
