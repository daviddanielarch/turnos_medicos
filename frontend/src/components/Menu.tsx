import { LucideIcon, MoreHorizontal } from "lucide-react";
import { useEffect, useRef, useState } from "react";

export interface MenuItem {
    label: string;
    icon: LucideIcon;
    onSelect: () => void;
    danger?: boolean;
}

interface Props {
    label: string;
    items: MenuItem[];
    disabled?: boolean;
}

/** A "⋯" button that opens a list of actions, closing on outside click or Escape */
export default function Menu({ label, items, disabled = false }: Props) {
    const [open, setOpen] = useState(false);
    const anchorRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (!open) return;
        const close = (event: Event) => {
            if (event instanceof KeyboardEvent ? event.key === "Escape" : !anchorRef.current?.contains(event.target as Node)) {
                setOpen(false);
            }
        };
        document.addEventListener("pointerdown", close);
        document.addEventListener("keydown", close);
        return () => {
            document.removeEventListener("pointerdown", close);
            document.removeEventListener("keydown", close);
        };
    }, [open]);

    return (
        <div className="menu-anchor" ref={anchorRef}>
            <button
                type="button"
                className="icon-btn"
                aria-label={label}
                aria-haspopup="menu"
                aria-expanded={open}
                onClick={() => setOpen(!open)}
                disabled={disabled}
            >
                <MoreHorizontal size={20} />
            </button>
            {open && (
                <div className="menu" role="menu" aria-label={label}>
                    {items.map(({ label: itemLabel, icon: Icon, onSelect, danger }) => (
                        <button
                            key={itemLabel}
                            type="button"
                            role="menuitem"
                            className={`menu-item${danger ? " menu-item-danger" : ""}`}
                            onClick={() => {
                                setOpen(false);
                                onSelect();
                            }}
                        >
                            <Icon size={18} />
                            {itemLabel}
                        </button>
                    ))}
                </div>
            )}
        </div>
    );
}
