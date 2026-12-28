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

    interpretWeather(forecast) {
        if(forecast.sunshine == 0) {
            if (forecast.precipitation != 0) {
                if (forecast.temperature < 0) {
                    return ("Snow")
                }
                else {
                    return ("Rain")
                }
            } else {
                return ("Cloud cover")
            }
        }
        else {
            return ("Partly cloudy")
        }
    },

    getTripFromAPI() {
        console.log("Getting trip...")

        function gotJSONACB(json) {
            this.trip = json
            for (let i = 0; i < this.trip.length; i++) {
                if(this.trip[i] == undefined || this.trip[i] == null) {
                    console.log("WARNING: TRIP", i, "IS UNDEFINED!", this.trip[i])
                }
                this.trip[i].expanded = true
                this.trip[i].departure = this.convertTime(this.trip[i].departure)
                this.trip[i].arrival = this.convertTime(this.trip[i].arrival)

                this.trip[i].origin_weather = this.interpretWeather(this.trip[i].origin_forecast)
                this.trip[i].destination_weather = this.interpretWeather(this.trip[i].destination_forecast)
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





