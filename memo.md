---
layout: page
title: Memo
permalink: /memo/
---

{% assign memos = site.memo | sort: "date" | reverse %}

{% for memo in memos %}
<article>
  <h2>
    <a href="{{ memo.url }}">{{ memo.title }}</a>
  </h2>
  <p>{{ memo.date | date: "%Y-%m-%d" }}</p>
</article>
{% endfor %}