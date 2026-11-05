# ID1214 project - ML clothes decision model

The project will take data from `SMHI API`. We will train a ML model on the data they have recieved close to KTH campus. 

## Our plan

1. Create a parser script that will retrieve data from the API and store it in a SQLite database to build our `Dataset`.
2. Research possible ML algorithms to find the one that fits our case and data the best.
3. Build and train the model on our data with a `training set` and scoring it on a `testing set`.
4. Feature engineering to get the best possible model.
5. Build the application to run the model
