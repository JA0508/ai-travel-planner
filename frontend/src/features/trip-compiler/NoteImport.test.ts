import assert from "node:assert/strict";
import test from "node:test";
import { notePlaces, noteRequest } from "./NoteImportModel";

test("combine routes, labelled lists and place tags in reading order", () => {
  assert.deepEqual(notePlaces("Day1：洪崖洞 → 解放碑\n第2天：磁器口古镇-洪崖洞\n景点：解放碑、朝天门\n#重庆旅游 #鹅岭公园[话题]#"), ["洪崖洞", "解放碑", "磁器口古镇", "朝天门", "鹅岭公园"]);
});

test("extract a title from a forwarded share without retaining a URL or author", () => {
  assert.deepEqual(notePlaces("山丹马场野骑攻略 - 小林 | 小红书 http://xhslink.com/a/123\n复制后打开【小红书】查看笔记！"), ["山丹马场"]);
});

test("ignore links, airfare complaints and generic hashtags", () => {
  assert.deepEqual(notePlaces("https://xhslink.com/洪崖洞\n机票太贵了！#机票 #旅行攻略 #旅游 #重庆避雷"), []);
});

test("compose a deduplicated editable request without inventing trip constraints", () => {
  assert.equal(noteRequest("张掖", "2", ["山丹马场"]), "张掖两天，想去山丹马场。");
  assert.equal(noteRequest(" 重庆 ", "3", ["洪崖洞", " 解放碑 ", "洪崖洞"]), "重庆三天，想去洪崖洞、解放碑。");
  assert.equal(noteRequest("", "", ["洪崖洞"]), "想去洪崖洞。");
  assert.equal(noteRequest("重庆", "0", ["洪崖洞"]), "");
  assert.equal(noteRequest("重庆", "3", [" "]), "");
});

test("read a wish list while ignoring surrounding share text", () => {
  assert.deepEqual(notePlaces("杭州三日游攻略\n想去西湖、灵隐寺和龙井村。\n机建燃油费是认真的吗 http://xhslink.com/abc"), ["西湖", "灵隐寺", "龙井村"]);
});

test("ignore negated recommendations and generic travel tags", () => {
  assert.deepEqual(notePlaces("不想去西湖\n#不推荐洪崖洞 #重庆旅游攻略 #旅行日记"), []);
});

test("handle adjacent tags, map pins and share titles with decorations", () => {
  assert.deepEqual(notePlaces("🐎山丹马场野骑攻略｜分享\n📍洪崖洞\n#灵隐寺#龙井村"), ["山丹马场", "洪崖洞", "灵隐寺", "龙井村"]);
});

test("WeChat titles keep concrete stops and separate city hints from sightseeing", () => {
  assert.deepEqual(notePlaces("机建燃油费是认真的吗\n山丹马场野骑攻略\n一定要在淡季去张掖\n淡季甘南环线 人均"), ["山丹马场"]);
  assert.deepEqual(notePlaces("洪崖洞、李子坝轻轨站、鹅岭二厂、山城步道、南山一棵树\n📍山丹马场 | 野骑攻略"), ["洪崖洞","李子坝轻轨站","鹅岭二厂","山城步道","南山一棵树","山丹马场"]);
});

import { noteLinks, timedLines, appendNote } from "./noteSources";

test("only offers explicit supported share URLs and deduplicates them", () => {
  assert.deepEqual(noteLinks("看 https://xhslink.com/a/ABC，复制 https://xhslink.com/a/ABC\nhttps://www.xiaohongshu.com/explore/123?x=1&b=2"), ["https://xhslink.com/a/ABC", "https://www.xiaohongshu.com/explore/123?x=1&b=2"]);
  assert.deepEqual(noteLinks("https://xhslink.com.evil.com/p https://evil.example/xhslink.com/a"), []);
});

test("recommended times remain source hints, not fixed events", () => {
  const source = "09:30 西湖\n下午 2 点 灵隐寺\n09:30 西湖\n10:00-11:30 龙井村";
  assert.deepEqual(timedLines(source), ["09:30 西湖","下午 2 点 灵隐寺","10:00-11:30 龙井村"]);
  assert.deepEqual(notePlaces(source), ["西湖","灵隐寺","龙井村"]);
  assert.equal(appendNote("第一篇","第二篇"), "第一篇\n第二篇");
  assert.equal(appendNote("第一篇","第一篇"), "第一篇");
});

test("WeChat escaped share preserves the title and normalizes only the scheme", () => {
  const share = String.raw`山丹马场野骑攻略 ❄️祁连山的雪 ... https\://xhslink.com/o/test-note 带上口令，来【小红书】看笔记全文\~`;
  assert.deepEqual(noteLinks(share), ["https://xhslink.com/o/test-note"]);
  assert.deepEqual(notePlaces(share), ["山丹马场"]);
  assert.deepEqual(noteLinks(String.raw`https\://xhslink.com.example.org/o/test`), []);
});

import { sharePlaceHints } from "./NoteImportModel";

test("share captions yield optional geographic clues separately from the trip stops", () => {
  const text = "山丹马场野骑攻略 ❄️祁连山的雪见过霍去病也见过我 ... https://xhslink.com/o/sample";
  assert.deepEqual(notePlaces(text), ["山丹马场"]);
  assert.deepEqual(sharePlaceHints(text), ["祁连山"]);
  assert.deepEqual(sharePlaceHints("不去祁连山的理由 https://xhslink.com/o/no"), []);
  assert.deepEqual(sharePlaceHints("景点：祁连山\n" + text), []);
  assert.deepEqual(sharePlaceHints("https://xhslink.com/o/only"), []);
});

import { originalNotes, mergeCopiedText } from "./copiedNote";

test("open only recognized original note paths and upgrade legacy links", () => {
  assert.deepEqual(originalNotes(String.raw`https\://xhslink.com/o/test http://www.xiaohongshu.com/discovery/item/abc?x=2
https://xhslink.com.evil.com/o/test https://xhslink.com/login/other https://www.xiaohongshu.com/redirect https://xhslink.com/o/test`),
    ["https://xhslink.com/o/test", "https://www.xiaohongshu.com/discovery/item/abc?x=2"]);
});

test("merging copied body protects existing text and catches a repeated share or overflow", () => {
  const source = "山丹马场野骑攻略 https://xhslink.com/o/test";
  for (const text of [" ", source, "https://xhslink.com/o/test", "a".repeat(12001)]) {
    assert.ok("error" in mergeCopiedText(source, text));
  }
  assert.deepEqual(mergeCopiedText(source, " 景点：七彩丹霞 "), {text: source + "\n景点：七彩丹霞"});
});

test("copied route with timed stops and annotations yields editable places only", () => {
  assert.deepEqual(notePlaces("Day1：09:30 山丹马场（野骑） → 15:00 七彩丹霞（看日落）"), ["山丹马场", "七彩丹霞"]);
});

test("a standalone stop is not a duplicate of part of a caption", () => {
  assert.deepEqual(mergeCopiedText("西湖边", "西湖"), {text:"西湖边\n西湖"});
  assert.ok("error" in mergeCopiedText("西湖边\n西湖\n灵隐寺", "西湖"));
});
