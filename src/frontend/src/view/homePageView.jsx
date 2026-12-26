import "/src/scripts/generalStyle.css"

export function HomePageView(props) {
    function onGetLocationClick() {
        props.getFullTrip()
    }
    return (
        <div>
            {
                props.latitude
                    ?
                <div>
                    {
                        props.trip != {}
                            ?
                        <div>

                        </div>
                            :
                        <div>Loading...</div>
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