import { initials } from "../format";

export type AvatarTone = "primary" | "solid" | "success" | "warning" | "neutral";

interface Props {
    name: string;
    tone?: AvatarTone;
    size?: "small" | "medium" | "large";
    // Rounded square instead of a circle, for searches
    square?: boolean;
}

export default function Avatar({ name, tone = "primary", size = "large", square = false }: Props) {
    const classes = ["avatar", `tone-${tone}`, size !== "large" && `avatar-${size}`, square && "tile"];
    return (
        <span className={classes.filter(Boolean).join(" ")} aria-hidden="true">
            {initials(name)}
        </span>
    );
}
