---
layout: page
title: GravPor
---

ゲーム制作と日々の記録。

- 🎮 ゲームの紹介
- 📓 [Blog：日記と開発ログ](/blog/)
- 📷 [Memo：写真とひとこと](/memo/)

のんびり更新していきます。

---

## 🆕 最新のブログ

<ul>
{% for post in site.posts limit:3 %}
  <li>
    <strong>{{ post.date | date: "%Y-%m-%d" }}</strong><br>
    <a href="{{ post.url | relative_url }}">{{ post.title | escape }}</a>
  </li>
{% endfor %}
</ul>

---
