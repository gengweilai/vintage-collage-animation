#!/usr/bin/env python3
"""Headless, offline verification of a completed local collage lesson."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('html', type=Path)
    parser.add_argument('--screenshots', type=Path, default=Path('output/checks'))
    parser.add_argument('--browser-executable', type=Path, help='Optional installed Chromium/Chrome executable')
    args = parser.parse_args()
    if not args.html.is_file():
        parser.error('HTML file is missing')
    args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        # Fixed software rendering removes GPU-specific first-composite dithering.
        launch = {'headless': True, 'args': ['--force-color-profile=srgb', '--disable-gpu']}
        if args.browser_executable:
            launch['executable_path'] = str(args.browser_executable)
        browser = pw.chromium.launch(**launch)
        try:
            context = browser.new_context(viewport={'width': 1920, 'height': 1080}, device_scale_factor=1)
            context.set_offline(True)
            page = context.new_page()
            errors, remote = [], []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('request', lambda req: remote.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
            page.goto(args.html.resolve().as_uri() + '?export=1')
            page.evaluate('() => window.__ready')
            page.evaluate('() => { window.__timelines.course.pause(); }')
            images = page.evaluate('() => [...document.images].map(i=>({loaded:i.complete&&i.naturalWidth>0}))')
            spec = page.evaluate('() => ({duration:COURSE.duration,hold:COURSE.hold,scenes:COURSE.scenes.map(s=>({start:s.start,end:s.end}))})')
            seek = page.evaluate('''() => {
                const tl=window.__timelines.course;
                const times=Array.from({length:91},(_,i)=>COURSE.duration*i/90);
                for(const s of COURSE.scenes.slice(1))times.push(s.start-.001,s.start,s.start+.001);
                const snap=()=>JSON.stringify([...document.querySelectorAll('#stage *')].map(n=>[n.getAttribute('class'),n.getAttribute('style'),n.getAttribute('cx'),n.getAttribute('cy'),n.id==='subtitle'?n.textContent:null]));
                const saved=times.map(t=>{tl.seek(t,true);return snap()});const failed=[];
                for(const t of [...times].reverse()){tl.seek(t,true);if(saved[times.indexOf(t)]!==snap())failed.push(t)}
                return {samples:times.length,failed,duration:tl.duration()};
            }''')
            cdp = context.new_cdp_session(page)
            cdp.send('DOM.enable')
            cdp.send('CSS.enable')
            doc = cdp.send('DOM.getDocument')
            pixels, fonts = [], set()
            for index, scene in enumerate(spec['scenes'], 1):
                time = scene['start'] + (scene['end'] - scene['start']) * .7
                page.evaluate('(t) => {window.__timelines.course.seek(t,true)}', time)
                first = page.screenshot(path=str(args.screenshots / f'scene-{index}.png'), timeout=15000)
                page.evaluate('(t) => {const tl=window.__timelines.course;tl.seek(0,true);tl.seek(tl.duration(),true);tl.seek(t,true)}', time)
                second = page.screenshot(timeout=15000)
                pixels.append({'scene': index, 'identical': first == second})
                if first != second:
                    (args.screenshots / f'scene-{index}-reverse.png').write_bytes(second)
                nodes = cdp.send('DOM.querySelectorAll', {'nodeId': doc['root']['nodeId'], 'selector': '.card,#subtitle'})
                for node_id in nodes['nodeIds']:
                    result = cdp.send('CSS.getPlatformFontsForNode', {'nodeId': node_id})
                    fonts.update(f['postScriptName'] for f in result['fonts'] if f['glyphCount'])
            freeze = page.evaluate('''()=>{const tl=window.__timelines.course;tl.seek(COURSE.duration-COURSE.hold,true);const a=document.querySelector('#stage').innerHTML;tl.seek(COURSE.duration,true);return a===document.querySelector('#stage').innerHTML}''')
            stage = page.evaluate('''()=>{const r=document.querySelector('#stage').getBoundingClientRect();return {width:r.width,height:r.height,controls:getComputedStyle(document.querySelector('#controls')).display}}''')
            page.goto(args.html.resolve().as_uri())
            page.evaluate('() => window.__ready')
            autoplay = page.evaluate('() => !window.__timelines.course.paused()')
            page.locator('#jumps button').nth(1).click()
            jump = page.evaluate('() => window.__timelines.course.time()')
            page.locator('#scrub').focus()
            page.keyboard.press('ArrowRight')
            scrub = page.evaluate('() => window.__timelines.course.time()')
            page.locator('#replay').click()
            replay = page.evaluate('() => !window.__timelines.course.paused()')
            allowed = {'SimHei', 'STKaiti', 'MicrosoftYaHei', 'MicrosoftYaHei-Bold'}
            result = {'offline': True, 'headless': True, 'image_count': len(images),
                      'images_loaded': bool(images) and all(i['loaded'] for i in images),
                      'seek': seek, 'pixels': pixels, 'final_hold': freeze, 'fonts': sorted(fonts),
                      'stage': stage, 'controls': {'autoplay': autoplay, 'jump': jump, 'scrub': scrub, 'replay': replay},
                      'errors': errors, 'remote_requests': remote}
            result['passed'] = (result['images_loaded'] and not seek['failed'] and all(p['identical'] for p in pixels)
                                and freeze and not errors and not remote and bool(fonts) and fonts <= allowed
                                and stage == {'width': 1920, 'height': 1080, 'controls': 'none'}
                                and autoplay and replay and spec['scenes'][1]['start'] <= jump < spec['scenes'][1]['end']
                                and scrub > jump)
            (args.screenshots / 'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result['passed'] else 1
        finally:
            browser.close()


if __name__ == '__main__':
    raise SystemExit(main())
