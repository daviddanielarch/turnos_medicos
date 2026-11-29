/** The "Pulso" logo's mark (a calendar with a heartbeat), drawn in the current color */
export default function LogoMark({ size }: { size: number }) {
    return (
        <svg
            width={size}
            height={size}
            viewBox="15 14 70 70"
            fill="none"
            stroke="currentColor"
            strokeWidth={7}
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
        >
            <rect x="20" y="27" width="60" height="52" rx="11" />
            <path d="M36 19v14M64 19v14" />
            <path d="M29 57h10l5-10 8 20 5-10h14" />
        </svg>
    );
}
