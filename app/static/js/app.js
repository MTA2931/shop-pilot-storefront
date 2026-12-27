
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const menuButton = document.getElementById(
        "mobile-menu-button"
    );

    const navigation = document.getElementById(
        "main-nav"
    );

    if (!menuButton || !navigation) {
        return;
    }

    menuButton.addEventListener("click", () => {
        const isOpen = navigation.classList.toggle(
            "is-open"
        );

        menuButton.setAttribute(
            "aria-expanded",
            String(isOpen)
        );
    });

    document.addEventListener("click", (event) => {
        const clickedInsideMenu =
            navigation.contains(event.target);

        const clickedButton =
            menuButton.contains(event.target);

        if (!clickedInsideMenu && !clickedButton) {
            navigation.classList.remove("is-open");

            menuButton.setAttribute(
                "aria-expanded",
                "false"
            );
        }
    });
});
