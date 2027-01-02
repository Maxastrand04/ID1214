import "/src/scripts/sidebarStyle.css"

export function SidebarView(props) {
    function clickDirectBtnACB(event) {
        props.directionEventACB(event.target);
    }

    function extendSideBarACB(event) {
        const sidebar = event.target.closest(".sidebar");

        if (sidebar) {
            sidebar.classList.toggle("extended");
            props.toggleSideBarEventACB();
        }
    }

    return (
        <div className="sidebar">
            <table>
                <tbody>
                    <tr>
                        <td>
                            <button className="hamburgerButton lmawt mediumText" onClick={extendSideBarACB}>{props.extended ? "✕" : "≡"}</button>
                        </td>
                    </tr>
                    <tr>
                        <td>
                            <div className="homeContainer">
                                <button className="homeButton" onClick={clickDirectBtnACB}>
                                    <img className="circularImage" src="/src/files/logo.png"/>
                                </button>
                                {props.extended ? <p className="lmawt mediumText">Home</p> : null}
                            </div>
                        </td>
                    </tr>
                    <tr>
                        <td>
                            <button className="sidebarButton lmawt mediumText" onClick={clickDirectBtnACB}>{props.extended ? "Settings" : "⚙"}</button>
                        </td>
                    </tr>
                    <tr>
                        <td>
                            <button className="sidebarButton lmawt mediumText" onClick={clickDirectBtnACB}>{props.extended ? "Credits" : "C"}</button>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    );
}