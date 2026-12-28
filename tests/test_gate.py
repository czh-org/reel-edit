import unittest
from reel import check, check_manifest, spoken


def fixture():
    shot = dict(start=0, end=60, source="take", sku="A", in_frame=15, out_frame=75,
                source_frames=90, source_fps=30, head=True, middle=True, tail=True, clear=True, action_ok=True, flags=[])
    line = dict(start=0, end=60, display="C8 MCT", speech="碳八MCT")
    return dict(schema=2, profile="in-feed/product-vo@1", audio="voiceover", project="demo", active_project="demo", target="cut_v02",
                existing=["cut_v01"], sku="A", reference="approved", frames=60, fps=30,
                shots=[shot], captions=[line], vo_frames=60, music_frames=60,
                overlay="dates", expected_overlay="dates", overlay_spoken=False,
                voice_review=True, mix_review=True)


class Gate(unittest.TestCase):
    def test_clean_manifest(self):
        check_manifest(fixture(), "in-feed/product-vo@1")

    def test_speech(self):
        for a,b in [("136元/3袋","一百三十六元三袋"),("215元/2桶","二百一十五元二桶"),
                    ("12%","百分之十二"),("85℃","八十五摄氏度"),("3克/袋","三克每袋"),
                    ("1克/桶","一克每桶"),("C8 MCT","碳八MCT")]:
            self.assertEqual(spoken(a), b)
        for s in ("0.5%","-5℃","1/8","1000","B12","0.5℃","−3℃"):
            with self.assertRaises(ValueError):
                spoken(s)

    def test_fail_closed(self):
        for track,changes in [("",dict(active_project="wrong", target="cut_v01", voice_review=False,
                                      music_frames=59, overlay_spoken=True, expected_overlay="wrong")),
                              ("shots",dict(sku="B",head=False,tail=False,action_ok=False,
                                            flags=["scissors"],start=1,out_frame=999,source_fps=50)),
                              ("captions",dict(speech="C八MCT",end=59))]:
            for key,value in changes.items():
                plan=fixture()
                (plan[track][0] if track else plan)[key]=value
                with self.subTest(key=key), self.assertRaises(ValueError):
                    check_manifest(plan, "in-feed/product-vo@1")


class StyleGate(unittest.TestCase):
    def test_different_briefs_do_not_inherit_sales_rules(self):
        from styles import PRODUCT
        for key in ('editorial/interview@1', 'in-feed/presenter@1'):
            plan = dict(schema=2, profile=key, project='demo', active_project='demo',
                        target='talk_v01', existing=[], fps=25, frames=250,
                        shots=[dict(fixture()['shots'][0], end=250, out_frame=315, source_frames=400)],
                        captions=[dict(start=10, end=120, display='原声中的一句话')],
                        audio='sync', sync_frames=250, sync_review=True,
                        meaning_review=True, mix_review=True)
            if key.startswith('editorial'):
                del plan['shots'][0]['sku']
            else:
                plan.update(sku='A', reference='demo')
            check_manifest(plan, key)
            if key.startswith("editorial"):
                self.assertEqual(check(plan, key), "manifest only")
            else:
                with self.assertRaisesRegex(ValueError, "requires"):
                    check(plan, key)
            with self.assertRaises(ValueError):
                check(plan, PRODUCT)
            for field, value in [('overlay','dates'), ('vo_frames',250), ('profile',PRODUCT),
                                 ('audio','voiceover'), ('sync_review',False)]:
                with self.subTest(field=field), self.assertRaises(ValueError):
                    check_manifest(dict(plan, **{field:value}), key)
