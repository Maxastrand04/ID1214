import { observer } from "mobx-react-lite";
import { SidebarView } from "../view/sidebarView";

const Sidebar = observer(
    function SidebarRender(props) {
        function hashDirectACB(target) {
            let location = "";
            if (target.outerText == "settings") {
                props.settingsModel.toggleSettings();
            }
            switch(target.outerText) {
                case "ⓘ":
                case "Home":
                    location = "";
                    break;
                case "⚙":
                case "Settings":
                    props.settingsModel.toggleSettings();
                    location = "settings";
                    break;
                case "C":
                case "Credits":
                    location = "credits";
                    break;
                default:
                    location = "";
                    console.error("No location found: \"", target, "\"");
                    break;
            }
            if (location != "settings") {
                window.location.hash = "#/" + location;
            }
        }
        
        function toggleSideBarACB() {
            props.settingsModel.toggleSideBarExtendedACB();
        }
        return <SidebarView
                directionEventACB={hashDirectACB}
                extended={props.settingsModel.sidebarExtended}
                toggleSideBarEventACB={toggleSideBarACB}
            />;
    }
)

export { Sidebar };