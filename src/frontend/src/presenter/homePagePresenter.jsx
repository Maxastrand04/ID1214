import { observer } from "mobx-react-lite";
import { HomePageView } from "../view/homePageView";

const HomePage = observer(
    function HomePageRender(props) {
        function getTrip() {
            props.model.getLocation()
        }

        return <HomePageView
            getFullTrip={getTrip}
            latitude={props.model.location.latitude}
            longitude={props.model.location.longitude}
            trip={props.model.trip}
        />;
    }
)

export { HomePage };