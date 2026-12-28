import "/src/scripts/generalStyle.css"
import "/src/scripts/stationStyle.css"

export function HomePageView(props) {
    function onGetLocationClick() {
        props.getFullTrip()
    }

    function renderStopsCB(stop) {
        return(
            <div
                key={crypto.randomUUID()}
            >
                <p className="stop-ball">{stop}</p>
            </div>
        )
    }

    function renderStationCB(station) {
        console.log(station)
        return(
            <div
                key={crypto.randomUUID()}
                className="station-card"
            >
                <p className="station-ball origin">
                    {station.origin}
                    <br/>
                    {station.departure}
                    <br/>
                    <br/>
                    {station.origin_weather}
                </p>
                {
                    station.expanded
                        ?
                    station.stops.map(renderStopsCB)
                        :
                    <div/>
                }
                <p className="station-ball destination">
                    {station.destination}
                    <br/>
                    {station.arrival}
                    <br/>
                    <br/>
                    {station.destination_weather}
                </p>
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