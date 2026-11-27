import {zonesPage} from "./pages/zones.js";
import {logbookPage} from "./pages/logbook.js";
import {dialPage} from "./pages/dial.js";
import {coachPage} from "./pages/coach.js";

export default {
  title:"回弹尺",
  subtitle:"乒乓球发球机入台标定",
  pages:[
    {id:"zones", title:"球台目标板", render:zonesPage},
    {id:"log", title:"发球落点簿", render:logbookPage},
    {id:"dial", title:"档位配球", render:dialPage},
    {id:"coach", title:"教练交接", render:coachPage},
  ],
};
