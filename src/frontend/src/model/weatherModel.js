import {action} from "mobx"

export const weatherModel = {
    trip: null,
    location: {
        latitude: null,
        longitude: null
    },

    getLocation() {
        function successACB(response) {
            this.location = response.coords
            //this.location.latitude = 59.365237  //spoof for testing
            //this.location.longitude = 18.050958 //spoof for testing
            console.log(this.location)
            this.getTripFromAPI()
        }
        const actionSuccessACB = action(successACB.bind(this))
        function errorACB(error) {
            console.error('Error getting location: ', error)
        }

        const options = {
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 300000
        }

        try {
            navigator.geolocation.getCurrentPosition(actionSuccessACB, errorACB, options)
        }
        catch (error) {
            console.error(error)
        }
    },

    convertTime(timeString) {
        const time = timeString.split("T")[1].split("Z")[0].split(":")
        return(time[0] + ":" + time[1])
    },

    toggleExpanded(id) {
        this.trip[id].expanded = !this.trip[id].expanded
    },

    getTripFromAPI() {
        console.log("Getting trip...")

        function gotJSONACB(json) {
            this.trip = json
            for (let i = 0; i < this.trip.length; i++) {
                let t = this.trip[i]
                if(t == undefined || t == null) {
                    console.log("WARNING: TRIP", i, "IS UNDEFINED!", t)
                }
                t.expanded = false
                t.origin = t.origin.split(",")[0]
                t.destination = t.destination.split(",")[0]
                t.departure = this.convertTime(t.departure)
                t.arrival = this.convertTime(t.arrival)
                t.id = i
                for (let j = 0; j < t.stops.length; j++) {
                    t.stops[j].id = i + ":" + j
                }

                let dmin = Number(t.departure.split(":")[0] * 60) + Number(t.departure.split(":")[1])
                let amin = Number(t.arrival.split(":")[0] * 60) + Number(t.arrival.split(":")[1])
                t.time_difference = amin - dmin
            }
            console.log(this.trip)
        }

        const actionGotJSONACB = action(gotJSONACB.bind(this))

        function gotResponseACB(response) {
            if (response.status != 200) {
                console.error("Invalid response from API: ", response.status)
            }
            const json = response.json()
            return json;
        }

        const params = new URLSearchParams({
            latitude: this.location.latitude,
            longitude: this.location.longitude
        })

        try {
            const URL = "http://localhost:8000/tripWeather?" + params
            fetch(URL).then(gotResponseACB.bind(this)).then(actionGotJSONACB)
        }
        catch (error) {
            console.error(error)
        }
    }
}






