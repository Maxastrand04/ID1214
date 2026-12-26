import { observable, configure, reaction } from "mobx";

import { settingsModel } from "./settingsModel";
import { weatherModel } from "./weatherModel";

export const reactiveSettingsModel = observable(settingsModel);
export const reactiveWeatherModel = observable(weatherModel);