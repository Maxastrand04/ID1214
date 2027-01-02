import { observer } from "mobx-react-lite";
import { HomePageView } from "../view/homePageView";

const HomePage = observer(
    function HomePageRender(props) {
        function getTrip() {
            props.model.getLocation()
        }

        function toggleExpandStops(id) {
            props.model.toggleExpanded(id);
        }

        return <HomePageView
            getFullTrip={getTrip}
            toggleExpandStops={toggleExpandStops}
            latitude={props.model.location.latitude}
            longitude={props.model.location.longitude}
            trip={props.model.trip}
        />;
    }
)

export { HomePage };