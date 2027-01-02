import "/src/scripts/generalStyle.css"
import "/src/scripts/stationStyle.css"

export function HomePageView(props) {
    function onGetLocationClick() {
        props.getFullTrip()
    }

    function expandStops(stationID) {
        props.toggleExpandStops(stationID)
        console.log("Expanded: ", props.trip[stationID].expanded)
    }

    function renderStopsCB(stop) { //unused
        return(
            <div
                key={stop.id}
            >
                <p className="stop-ball">{stop.name.split(",")[0]}</p>
            </div>
        )
    }

    function renderStationCB(station) {
        console.log(station)
        return(
            <div
                key={station.id}
                className="station-card"
                onClick={() => expandStops(station.id)}
            >
                {
                    station.transport == "Walk"
                        ?
                    <div className="walk-card">
                        <p className="station-ball origin">
                            {station.origin}
                            <br/>
                            {station.departure}
                        </p>
                        <div className="walk-middle">
                            <img
                                className="clothing-image"
                                src={"/src/files/clothes/" + station.origin_weather + ".png"}
                                alt={"The appropriate clothing for this weather:" + station.origin_weather}
                            />
                            <div className="h-line">
                                {station.origin_weather}
                                <br/>
                                {station.transport} for {station.time_difference} min.
                            </div>
                        </div>
                        <p className="station-ball destination">
                            {station.destination}
                            <br/>
                            {station.arrival}
                        </p>
                    </div>
                        :
                        station.transport.includes("Buss")
                            ?
                        <div className="vehicle-card">
                            <p className="station-ball bus">
                                {station.origin}
                                <br/>
                                {station.departure}
                            </p>
                            <div className="v-line bus"></div>
                            <p className="station-ball bus">
                                {station.destination}
                                <br/>
                                {station.arrival}
                            </p>
                        </div>
                            :
                            station.transport.includes("Pendeltåg")
                                ?
                            <div className="vehicle-card">
                                <p className="station-ball commute">
                                    {station.origin}
                                    <br/>
                                    {station.departure}
                                </p>
                                <div className="v-line commute"></div>
                                <p className="station-ball commute">
                                    {station.destination}
                                    <br/>
                                    {station.arrival}
                                </p>
                            </div>
                                :
                                station.transport.includes("tunnelbanans röda linje")
                                    ?
                                <div className="vehicle-card">
                                    <p className="station-ball tube-r">
                                        {station.origin}
                                        <br/>
                                        {station.departure}
                                    </p>
                                    <div className="v-line tube-r"></div>
                                    <p className="station-ball tube-r">
                                        {station.destination}
                                        <br/>
                                        {station.arrival}
                                    </p>
                                </div>
                                    :
                                    station.transport.includes("tunnelbanans gröna linje")
                                        ?
                                    <div className="vehicle-card">
                                        <p className="station-ball tube-g">
                                            {station.origin}
                                            <br/>
                                            {station.departure}
                                        </p>
                                        <div className="v-line tube-g"></div>
                                        <p className="station-ball tube-g">
                                            {station.destination}
                                            <br/>
                                            {station.arrival}
                                        </p>
                                    </div>
                                        :
                                        station.transport.includes("tunnelbanans blå linje")
                                            ?
                                        <div className="vehicle-card">
                                            <p className="station-ball tube-b">
                                                {station.origin}
                                                <br/>
                                                {station.departure}
                                            </p>
                                            <div className="v-line tube-b"></div>
                                            <p className="station-ball tube-b">
                                                {station.destination}
                                                <br/>
                                                {station.arrival}
                                            </p>
                                        </div>
                                            :
                                            station.transport.includes("Spårvagn")
                                                ?
                                            <div className="vehicle-card">
                                                <p className="station-ball l-rail">
                                                    {station.origin}
                                                    <br/>
                                                    {station.departure}
                                                </p>
                                                <div className="v-line l-rail"></div>
                                                <p className="station-ball l-rail">
                                                    {station.destination}
                                                    <br/>
                                                    {station.arrival}
                                                </p>
                                            </div>
                                                :
                                            <div>UNKNOWN TRANSPORT {station.transport}</div> //Kolla efter tunnelbana?
                }
            </div>
        )
    }

    return (
        <div>
            {
                props.latitude && props.longitude
                    ?
                <div>
                    {
                        props.trip
                            ?
                        <div>
                            {
                                props.trip.map(renderStationCB)
                            }
                        </div>
                            :
                        <div className="lmawt">Loading...</div>
                    }
                </div>
                    :
                <div className="homePage">
                    <h1 className="blueGradient bigText">KTH Weather Finder</h1>
                    <h2 className="rainbowGradient smallText">To truly be lost, is to always need a map.</h2>
                    <br/>
                    <br/>
                    <p className="mediumText lmawt">Let us help you find your way:</p>
                    <button className="bigButton lmabt mediumText" onClick={onGetLocationClick}>Click here to get trip to KTH, and the clothes you will need.</button>
                </div>
            }
        </div>
    )
}