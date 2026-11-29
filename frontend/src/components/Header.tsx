import { RefreshCw } from "lucide-react";
import { ReactNode } from "react";
import { AccountSummary, LogoutButton } from "./Account";

interface HeaderProps {
    title: string;
    // Shows a reload button; installed PWAs have no pull-to-refresh
    onRefresh?: () => void;
    refreshing?: boolean;
    // The page's own buttons, shown beside the title
    actions?: ReactNode;
}

export default function Header({ title, onRefresh, refreshing = false, actions }: HeaderProps) {
    return (
        <header className="header">
            <div className="header-titles">
                <h1 className="header-title">{title}</h1>
                {/* On desktop the sidebar shows the account instead */}
                <div className="mobile-only">
                    <AccountSummary />
                </div>
            </div>
            {actions}
            {onRefresh && (
                <button className="icon-btn" onClick={onRefresh} disabled={refreshing} aria-label="Actualizar">
                    <RefreshCw size={20} className={refreshing ? "spin" : undefined} />
                </button>
            )}
            <div className="mobile-only">
                <LogoutButton compact />
            </div>
        </header>
    );
}
