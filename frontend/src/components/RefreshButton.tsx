import { RefreshCw } from "lucide-react";

interface Props {
    onRefresh: () => void;
    refreshing: boolean;
}

// Installed PWAs have no pull-to-refresh
export default function RefreshButton({ onRefresh, refreshing }: Props) {
    return (
        <button
            type="button"
            className="btn btn-secondary refresh-btn"
            onClick={onRefresh}
            disabled={refreshing}
            aria-label="Actualizar"
        >
            <RefreshCw size={16} className={refreshing ? "spin" : undefined} />
            <span className="desktop-only">Actualizar</span>
        </button>
    );
}
