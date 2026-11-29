import { LucideIcon } from "lucide-react";
import { ReactNode } from "react";

interface Props {
    icon: LucideIcon;
    title: string;
    hint?: string;
    // An optional call to action under the hint
    children?: ReactNode;
}

export default function EmptyState({ icon: Icon, title, hint, children }: Props) {
    return (
        <div className="card empty-state">
            <span className="empty-icon">
                <Icon size={26} />
            </span>
            <div className="empty-title">{title}</div>
            {hint && <div className="empty-hint">{hint}</div>}
            {children}
        </div>
    );
}
