import argparse

from playwright.sync_api import sync_playwright
from pathlib import Path
import json


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8188")
    parser.add_argument("--channel", default=None)
    parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    w = json.loads((root / "workflows/chotu-tts.json").read_text())
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            channel=args.channel,
            headless=True,
            args=["--autoplay-policy=user-gesture-required"],
        )
        p = b.new_page(viewport={"width": 1800, "height": 970})

        p.add_init_script("""window.played=[];window.ended=0;
  const original=AudioBufferSourceNode.prototype.start;
  AudioBufferSourceNode.prototype.start=function(t){
  this.addEventListener('ended',()=>window.ended++);
  window.played.push([t,this.buffer.duration,this.context.state,this.buffer.sampleRate,performance.now()]);
  return original.apply(this,arguments)
  }""")
        p.goto(args.url)
        p.wait_for_function("window.app?.graph && window.app?.canvas")
        p.wait_for_timeout(1300)
        p.evaluate(
            """async w=>{
  await app.loadGraphData(w);
  const {api}=await import('/scripts/api.js');
  api.addEventListener('execution_success',()=>window.success=performance.now())
  app.canvas.links_render_mode=0;
  app.canvas.ds.scale=1.25;
  app.canvas.ds.offset=[60,60];
  app.canvas.setDirty(true,true);
  }""",
            w,
        )

        p.mouse.click(950, 820)
        p.evaluate("app.queuePrompt(0,1)")
        p.wait_for_function("window.success && played.length>1", timeout=30000)
        p.wait_for_timeout(800)
        assert p.evaluate(
            "played.every(([t,d,state,rate],i)=>rate===24000 && state==='running' && (!i || Math.abs(played[i-1][0]+played[i-1][1]-t)<0.001))"
        )

        if args.screenshot:
            p.screenshot(
                clip={"x": 90, "y": 165, "width": 1560, "height": 540},
                path=str(args.screenshot),
            )
        p.wait_for_function("ended===played.length", timeout=10000)
        count = p.evaluate("ended")
        assert p.evaluate("ended===played.length && ended>1 && played[0][4]<success")
        p.evaluate("app.queuePrompt(0,1)")
        p.get_by_text("Stop Chotu audio", exact=True).click(timeout=4000)
        p.wait_for_timeout(600)
        assert p.evaluate("ended===played.length && ended>=" + str(2 * count))
        p.evaluate(
            "app.graph._nodes[1].widgets.at(-1).value=false;window.played=[];window.success=0;app.queuePrompt(0,1)"
        )
        p.wait_for_function("window.success>0", timeout=4000)
        assert p.evaluate("played.length===0")


if __name__ == "__main__":
    main()
