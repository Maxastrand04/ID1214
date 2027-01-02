import { observer } from "mobx-react-lite";
import { CreditView } from "../view/creditView";

const Credits = observer(
    function CreditsRender() {
        return (
            <CreditView/>
        );
    }
)

export { Credits };