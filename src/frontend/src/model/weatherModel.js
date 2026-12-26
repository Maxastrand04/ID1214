export const weatherModel = {
    trip: {},
    location: {},

    getLocation() {
        function successACB(response) {
            this.location = response.coords
            console.log(this.location)
            this.getTripFromAPI()
        }
        function errorACB(error) {
            console.error('Error getting location: ', error)
        }

        const options = {
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 300000
        }

        try {
            navigator.geolocation.getCurrentPosition(successACB.bind(this), errorACB, options)
        }
        catch (error) {
            console.error(error)
        }
    },

    getTripFromAPI() {
        console.log("Getting trip...")

        function gotResponseACB(response) {
            console.log(response)
        }

        const params = new URLSearchParams({
            latitude: this.location.latitude,
            longitude: this.location.longitude
        })

        try {
            const URL = "http://localhost:8000/tripWeather?" + params
            fetch(URL).then(gotResponseACB)
        }
        catch (error) {
            console.error(error)
        }
    }
}
