import { observer } from "mobx-react-lite";
import { Sidebar } from "./presenter/sidebarPresenter";
import { HomePage } from "./presenter/homePagePresenter";
import { Settings } from "./presenter/settingsPresenter";
import { Credits } from "./presenter/creditsPresenter";

import { createHashRouter, RouterProvider, useParams } from "react-router-dom";

function makeRouter(props) {
    return createHashRouter([
        {
            path: "/",
            element: <HomePage model={props.weatherModel}/>
        },
        {
            path: "/credits",
            element: <Credits/>
        }
    ])
}

const ReactRoot = observer (
    function ReactRoot(props) {
        return (
            <div>
                <div>
                    <Sidebar settingsModel={props.settingsModel}/>
                </div>
                <div className="mainContent">
                    <RouterProvider router={makeRouter(props)} />
                </div>
                {
                    props.settingsModel.active
                        ?
                    <Settings settingsModel={props.settingsModel}/>
                        :
                    <div/>
                }
            </div>
        )
    }
)

export { ReactRoot };