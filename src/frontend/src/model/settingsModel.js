export const settingsModel = {
    active: false,
    accentColor: [],
    font: null,
    lightMode: false,
    sidebarExtended: false,

    toggleSettings() {
        this.active = !this.active;
    },

    setAccentColor(R, G, B) {
        this.accentColor = [R, G, B];
    },

    setFont(fontName) {
        this.font = fontName;
    },

    toggleLightMode() {
        this.lightMode = !this.lightMode;
    },

    toggleSideBarExtendedACB() {
        this.sidebarExtended = !this.sidebarExtended;
        console.log(this.sidebarExtended);
    }
}