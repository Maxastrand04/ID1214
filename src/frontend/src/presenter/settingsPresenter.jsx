import { observer } from "mobx-react-lite";
import { SettingsView } from "../view/settingsView";

const Settings = observer(
    function SettingsRender(props) {
        function toggleDarkModeACB() {
            console.log("toggled!");
            props.settingsModel.toggleLightMode();
        }
        return (
            <SettingsView
                toggleDarkModeACB={toggleDarkModeACB}
            />
        );
    }
)

export { Settings };