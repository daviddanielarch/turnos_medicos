import { ReactNode } from "react";

interface Props {
    title: string;
    subtitle?: string;
    children?: ReactNode;
}

/** A page's large title, with its actions on the right */
export default function PageHeader({ title, subtitle, children }: Props) {
    return (
        <header className="page-header">
            <div className="page-titles">
                <h1 className="page-title">{title}</h1>
                {subtitle && <p className="page-subtitle">{subtitle}</p>}
            </div>
            {children && <div className="page-actions">{children}</div>}
        </header>
    );
}
