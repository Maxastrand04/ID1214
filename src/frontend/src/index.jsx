import { createRoot } from "react-dom/client";
import { ReactRoot } from "/src/ReactRoot.jsx";
import { reactiveSettingsModel, reactiveWeatherModel } from "/src/model/reactiveModel";


const rootJSX = <ReactRoot
    settingsModel={reactiveSettingsModel}
    weatherModel={reactiveWeatherModel}
/>

createRoot(document.getElementById('root')).render(rootJSX);
//mountedApp.render(<div>hello world!</div>);  