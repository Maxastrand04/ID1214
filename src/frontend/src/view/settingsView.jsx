import "/src/scripts/generalStyle.css";
import "/src/scripts/settingsStyle.css";

export function SettingsView(props) {
    function toggleLightModeACB(event) {
        props.toggleDarkModeACB();
    }
    function toggleFancyFontACB(event) {

    }
    return (
        <div className="settingsMain">
            <h1>Settings</h1>
            <div className="settingsContainer">
                <div className="settingBox" onClick={toggleLightModeACB}>
                    <input type="checkbox"></input>
                    <span className="settingsDesc">Toggle Light Mode</span>
                </div>
                <div className="settingBox" onClick={toggleFancyFontACB}>
                    <input type="checkbox"></input>
                    <span className="settingsDesc">Fancy font</span>
                </div>
                <div className="settingBox" onClick={toggleLightModeACB}>
                    <input type="checkbox"></input>
                    <span className="settingsDesc">description 1</span>
                </div>
            </div>
        </div>
    )
}