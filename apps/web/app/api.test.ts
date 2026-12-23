import {describe,it,expect} from "vitest";
import {statusClass,pretty,layoutWorkflow} from "./api";
describe("UI data helpers",()=>{it("renders status categories",()=>{expect(statusClass("completed")).toBe("success");expect(statusClass("awaiting_approval")).toBe("warning");expect(statusClass("failed")).toBe("failure")});it("renders structured output",()=>expect(pretty({x:1})).toContain('"x": 1'))});

it("lays out a dependency DAG by depth regardless of input order",()=>{const layout=layoutWorkflow([{id:"merge",depends_on:["left","right"]},{id:"right",depends_on:["start"]},{id:"start",depends_on:[]},{id:"left",depends_on:["start"]}]);expect(layout.start.x).toBeLessThan(layout.left.x);expect(layout.left.x).toBe(layout.right.x);expect(layout.left.y).not.toBe(layout.right.y);expect(layout.merge.x).toBeGreaterThan(layout.left.x)});
