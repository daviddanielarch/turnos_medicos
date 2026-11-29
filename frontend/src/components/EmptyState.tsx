import { LucideIcon } from "lucide-react";

export default function EmptyState({ icon: Icon, title, hint }: { icon: LucideIcon; title: string; hint?: string }) {
    return (
        <div className="card empty-state">
            <Icon size={48} color="#d1d5db" />
            <div className="empty-title">{title}</div>
            {hint && <div className="empty-hint">{hint}</div>}
        </div>
    );
}
