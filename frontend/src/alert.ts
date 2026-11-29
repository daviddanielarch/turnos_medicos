export interface AlertButton {
    text: string;
    style?: "default" | "cancel" | "destructive";
    onPress?: () => void;
}

/**
 * The browser's alert/confirm, with the shape of React Native's Alert.alert:
 * one button shows an alert, more than one asks to confirm.
 */
export function showAlert(title: string, message?: string, buttons?: AlertButton[]) {
    const text = [title, message].filter(Boolean).join("\n\n");

    if (!buttons || buttons.length <= 1) {
        window.alert(text);
        buttons?.[0]?.onPress?.();
        return;
    }

    const cancelButton = buttons.find((button) => button.style === "cancel");
    const confirmButton = buttons.find((button) => button !== cancelButton);

    if (window.confirm(text)) {
        confirmButton?.onPress?.();
    } else {
        cancelButton?.onPress?.();
    }
}
