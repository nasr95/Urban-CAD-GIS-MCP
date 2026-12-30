<div dir="rtl">

بسم الله الرحمن الرحيم

# Urban CAD-GIS MCP: أداة واحدة للأوتوكاد والسيفيل ثري دي وArcGIS Pro وبلندر

السلام عليكم ورحمة الله وبركاته،

الحمد لله، والصلاة والسلام على رسول الله. هذه أداة مفتوحة المصدر تربط مساعد الذكاء الاصطناعي ببرامج AutoCAD و Civil 3D و ArcGIS Pro و Blender.

اطلب من الـ AI ما تريده على مشروعك، سواء مخطط أو تقسيم أراضي أو خلافه من لاندسكيب وGrading، وافهم طلبك، هتلاقي الأداة شغالة معاك زي الفل. ونصيحة لوجه الله: لا تكن إمعة تساق كالدابة بالـ AI، وكن محترم وسوقه إنت.

الـ MCP أداة مساعدة فقط لكل مهندس ومخطط وأي حد بيستخدم الكاد عمومًا، تسهل عليه الأوامر والتعديلات وتختصر الأعمال المتكررة،
وذلك عملًا بقول الله تعالى: ﴿وَتَعَاوَنُوا عَلَى الْبِرِّ وَالتَّقْوَىٰ﴾، واتباعًا لسنة الحبيب المصطفى: «من دلَّ على خيرٍ فله مثلُ أجرِ فاعلِه».

**انتقل إلى:** [التركيب برسالة واحدة](#التركيب-برسالة-واحدة) · [الفيديو](#من-أول-كروكي-وإسكتش-لحد-آخر-تفصيلة) · [ماذا تقدم الأداة](#ماذا-تقدم-الأداة) · [أمثلة على الطلبات](#أمثلة-على-الطلبات) · [ما تم اختباره](#ما-تم-اختباره-وما-لم-يكتمل) · [English](#in-english)

> **توضيح للأمانة:** لم تُبنَ هذه الأداة من الصفر. تم بناؤها وفقًا لأدوات وخوادم MCP موجودة أصلًا ومفتوحة المصدر، وهي [AutoCAD MCP Pro](https://github.com/U-C4N/Autocad-MCP) و[Civil 3D MCP](https://github.com/ctrlxbruce/Autocad-Civil3D-MCP) و[Nodal.AcadMcp](https://github.com/ed-fos/autocad-mcp) و[MCP for Blender](https://github.com/ahujasid/mcp-for-blender) في إصداره 2.3.4 المرخص MIT. وعملنا فيها هو المقارنة بينها ودمجها في أداة واحدة، والبحث بالعربية، وتوحيد الحماية والتركيب.

## ارسم المخطط مرة واحدة، واستخدمه في كل برنامج

**كروكي ← مخطط ← تسوية ← خريطة وبيانات ← مشهد ثلاثي الأبعاد**، بالإحداثيات نفسها من أولها لآخرها، وأنت تطلب بالعربية.

| | البرنامج | تستخدمه في | قل للمساعد مثلًا | نوع الربط |
|:---:|---|---|---|---|
| 📐 | **AutoCAD**<br>2013 إلى 2027 | الرسم والتعديل والطبقات والأبعاد والجداول واللوحات والطباعة | «رتّب الطبقات، وضع الأبعاد، وجهّز لوحة A1 بمقياس 1:1000» | مباشر |
| ⛰️ | **Civil 3D**<br>2026 و 2027 كاملًا، ومن 2013 للأساسيات | الأسطح والحفر والردم والمحاور والقطاعات والتسوية وتقسيم الأراضي | «قسّم الأرض إلى قطع 600 م²، ورقّمها، واحسب الحفر والردم» | مباشر |
| 🗺️ | **ArcGIS Pro**<br>3.3 أو أحدث | استعمالات الأراضي وجداول البيانات والتحليل المكاني والخرائط | «انقل المخطط، ولوّن القطع حسب الاستعمال، واعمل خريطة A3» | مباشر |
| 🧊 | **Blender**<br>4.2 أو أحدث | المباني بارتفاعاتها، والخامات والشمس والكاميرا والرندر | «ارفع الفيلات 8 متر، والشمس وقت العصر، واعمل رندر» | مباشر |
| 🏛️ | **عناصر Architecture**<br>داخل Civil 3D 2026 و 2027 | الأبواب والشبابيك والأسقف والواجهات الزجاجية، وقراءة الجدران والسلالم | «ضع أبوابًا وشبابيك في جدران الدور الأرضي، واعمل جدولًا بها» | مباشر |
| 📄 | **ملفات DXF**<br>بدون أي برنامج | المراجعة والتعديل وإخراج PDF | «راجع الملف واذكر الخطوط المكررة قبل التسليم» | ملف |
| 🌍 | **QGIS** وأي برنامج GIS | القطع والطرق والمباني طبقات ببياناتها | «راجع المخطط وصدّره GeoPackage» | ملف |

**السلسلة كلها في طلب واحد:** «راجع إغلاق القطع في الرسم، وانقله إلى ArcGIS بنظام KSA-GRF17 UTM 37N، ولوّن القطع حسب الاستعمال، واعمل خريطة A3 وصدّرها PDF، ثم انقل المخطط نفسه إلى Blender واعمل رندر».

> **الإصدار: ألفا 0.1.1.** إصلاحات: لم يعد Civil 3D يتوقف عند انقطاع اتصال المساعد، وتشغيل Civil 3D بدل AutoCAD العادي، والأدوات العامة تعمل في نفس نسخة Civil 3D، وصورة `c3d_doc_image` لم تعد سوداء، وصور `cad_batch` أصبحت ترجع. الرجاء تجربته على نسخة من الرسم وليس على الملف الأصلي، حتى تكتمل اختبارات الأداة تمامًا.

## أنت تقود، والأداة تنفذ

| | الميزة | ماذا تعني لك |
|:---:|---|---|
| ✋ | **القرار لك** | قبل أول تعديل يسألك البرنامج وينتظر موافقتك، ويذكر اسم المساعد الذي يطلب. هذا في أدوات إضافة Civil 3D وأدوات ArcGIS Pro |
| 📋 | **كل خطوة أمامك** | لوحة داخل Civil 3D تعرض الخطوة الجارية ونسبة الإنجاز، وإذا فشلت خطوة تذكر السبب |
| ✅ | **مراجعة قبل التسليم** | تتوقف وتنبهك إذا وجدت قطعة غير مغلقة، أو إحداثيات خارج النطاق، أو لوحة تقطعها حافة الورقة |
| 🔁 | **عدّل وأكمل من مكانك** | عدّل الرسم ثم جدّد المخطط في ArcGIS Pro أو Blender، وتبقى ألوانك وخاماتك وبياناتك كما هي |
| 🔒 | **على جهازك** | الاتصال بين الأداة وبرامجك داخل جهازك فقط، ومحمي برمز سري |

## التركيب برسالة واحدة

لتثبيت الأداة تلقائيًا على Windows، انسخ الرسالة التالية وأرسلها إلى Claude Code أو Codex على جهازك:

```text
ركّب لي Urban CAD-GIS MCP تلقائيًا، ونفّذ جميع الخطوات بنفسك. أوافق على تنزيل الأداة وتثبيتها.
استخدم الرابط التالي، وأضف الـ MCP والإضافات اللازمة:
https://github.com/nasr95/Urban-CAD-GIS-MCP
```

بعد انتهاء التركيب أعد تشغيل المساعد، وافتح رسمًا تجريبيًا، واكتب: «اعرض ملخص الرسم المفتوح».

<details>
<summary>خطوات المساعد (يقرؤها وينفذها وحده)</summary>

1. نزّل [Urban-Cad-Setup.cmd](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases/download/v0.1.1/Urban-Cad-Setup.cmd) في مجلد مؤقت، وشغّله من PowerShell وانتظر حتى 15 دقيقة: `& .\Urban-Cad-Setup.cmd /quiet`
2. لا تركّب AutoCAD أو Civil 3D أو Blender نفسها، ولا تغلق أي برنامج مفتوح.
3. الرمز 0: تم. الرمز 2: اطلب من المستخدم إغلاق البرامج المذكورة ثم شغّله مرة ثانية. الرمز 1: اقرأ ملف التفاصيل المذكور، واشرح الخطوة الناقصة وحلها.
4. إذا كنت مساعدًا غير Claude و Codex فأضف أمر الخادم المطبوع إلى إعدادات MCP عندك، ومعه `DISCOVERY_MODE=search`، واحتفظ بالإعدادات الموجودة.
5. لخّص ما تم، ثم اطلب من المستخدم إعادة تشغيل المساعد.

</details>

<details>
<summary>ماذا يركّب على جهازك؟</summary>

| ما يجده على الجهاز | ما يركّبه |
|---|---|
| أي إصدار من AutoCAD أو Civil 3D من 2013 إلى 2027 | الأداة نفسها، وتتصل بالإصدار المفتوح |
| Civil 3D 2026 أو 2027 | إضافة Civil 3D |
| Blender 4.2 أو أحدث | إضافة Blender داخل كل إصدار موجود، مفعّلة |
| ArcGIS Pro 3.3 أو أحدث | إضافة ArcGIS Pro. تظهر بعد إعادة فتح البرنامج |
| Claude Desktop أو Claude Code أو Codex | الربط بالأداة، بعد حفظ نسخة من إعدادات Claude Desktop و Codex |

لا يحتاج إلى Git أو uv أو صلاحيات مدير الجهاز. وإذا بدأ من داخل Claude Desktop فقد تظهر نافذة سوداء حتى ينتهي، لأنه يعيد تشغيل نفسه خارج مجلدات التطبيق الخاصة حتى ترى البرامج الإضافات.

</details>

وبدون مساعد يشغّل الأوامر: [حمّل الملف نفسه](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases/download/v0.1.1/Urban-Cad-Setup.cmd) وافتحه بضغطتين، واضغط «ابدأ التركيب». قد يظهر تحذير من Windows لأن الملف غير موقّع رقميًا، فلا تحمّله إلا من هذه الصفحة.

## من أول كروكي وإسكتش لحد آخر تفصيلة

[![حي سكني كامل: التخطيط والتسوية داخل Civil 3D 2027 ثم الإظهار في Blender](docs/assets/demo.webp)](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases/download/v0.0.6/demo-urban-cad-civil3d.mp4)

حي سكني على 54.7 فدان (0.23 كم²) حول بحيرة. الفكرة لمحمد نصرالله، وساعده Claude في التنفيذ والإظهار من خلال الأداة داخل Civil 3D 2027 على أرض تدريبية، على ثلاث مراحل:

| المرحلة | استخدمناها في | الطريقة |
|---|---|---|
| 1. أدوات AutoCAD | الحدود والشوارع والبلوكات و102 قطعة متوسط مساحتها 708.9 م² والمباني والشجر | إحداثيات محسوبة تُرسم مباشرة: Polyline و Hatch و Block، وكل عنصر على طبقته |
| 2. أدوات Civil 3D | سطح الأرض والحفر والردم وميول الشوارع ومناسيب المداخل | سطح TIN و Volume Surface للكميات، ومحور Alignment وقطاع طولي Profile لكل شارع |
| 3. Blender، خارج الأداة | إظهار المشروع بعد التنفيذ | نموذج ثلاثي الأبعاد من إحداثيات الرسم ومناسيبه، من بانوراما الموقع بالدرون حتى مناسيب مدخل فيلا |

التصميم الأول كان حفره 80,477 م³ وردمه 159,289 م³. وبعد تنزيله 36 سم أصبح الحفر 114,861 م³ والردم 114,869 م³، والأرقام مقروءة من الرسم.

بعدها التسوية التفصيلية: قطاعات طولية لـ25 شارعًا بميل طولي من 0.31% إلى 2.18% مقروء من Civil 3D، ومدخل ومنسوب تشطيب الدور الأرضي (FFL) لكل فيلا، وقطاع عرضي من محور الطريق إلى المبنى فوق خط الأرض الطبيعية. وبمراجعة المناسيب من الرسم: أكبر فرق عند 43 تقاطع شوارع هو 0.1 مم.

للأمانة: إحداثيات التخطيط حُسبت بكود Python كتبه Claude، ثم رُسمت بالأداة في 223 نداء زمنها 195 ثانية. سرعة العرض معدلة للشرح، والمشهد ثلاثي الأبعاد إظهار في Blender من إحداثيات الرسم نفسها. [الفيديو كاملًا بجودة عالية، 2:37 دقيقة](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases/download/v0.0.6/demo-urban-cad-civil3d.mp4).

</div>

# In English

Assalamu alaikum wa rahmatullahi wa barakatuh,

All praise is due to Allah, and peace and blessings be upon the Messenger of Allah. This is an open source tool that connects an AI assistant to AutoCAD, Civil 3D, ArcGIS Pro and Blender.

Ask the AI for what you want on your project, whether it is a plan, a land subdivision, landscape or grading. Understand your own request, and you will find the tool works very well with you. One piece of advice, for the sake of Allah: do not be a blind follower who is led by AI. Respect yourself, and be the one who drives it.

An MCP is only a helping tool for every engineer, planner and CAD user. It makes commands and edits easier and shortens repeated work. We share it following the words of Allah: "Cooperate in righteousness and piety" (Quran 5:2), and the Sunnah of our beloved Prophet: "Whoever guides someone to good will have a reward like the one who does it" (Sahih Muslim).

Merged and developed by the servant of Allah **Mohamed Mahmoud Nasrallah** ([nasr95](https://github.com/nasr95)), by the grace and generosity of Allah.

**Go to:** [Install with one message](#install-with-one-message) · [What it does](#what-it-does) · [Example requests](#example-requests) · [What was tested](#what-was-tested-and-what-is-not-complete) · [Contact](#contact)

> **Please note:** this tool was not built from zero. It is built on existing open source MCP servers: [AutoCAD MCP Pro](https://github.com/U-C4N/Autocad-MCP), [Civil 3D MCP](https://github.com/ctrlxbruce/Autocad-Civil3D-MCP), [Nodal.AcadMcp](https://github.com/ed-fos/autocad-mcp) and [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) in its MIT release 2.3.4. Our work is comparing them, merging them into one tool, adding the Arabic search, and unifying the safety rules and the installation.

**Draw the plan once, use it in every program.** Sketch, plan, grading, map and data, 3D scene: on the same coordinates from first to last.

| | Program | Use it for | Ask, for example | Link |
|:---:|---|---|---|---|
| 📐 | **AutoCAD**<br>2013 to 2027 | Drawing, editing, layers, dimensions, tables, sheets and plotting | "Sort the layers, add the dimensions and prepare an A1 sheet at 1:1000" | Live |
| ⛰️ | **Civil 3D**<br>2026 and 2027 in full, the basics from 2013 | Surfaces, cut and fill, alignments, profiles, grading and land subdivision | "Divide the land into 600 m² plots, number them and work out the cut and fill" | Live |
| 🗺️ | **ArcGIS Pro**<br>3.3 or later | Land use, attribute tables, spatial analysis and maps | "Bring the plan in, colour the plots by land use and make an A3 map" | Live |
| 🧊 | **Blender**<br>4.2 or later | Buildings at their heights, materials, sun, camera and rendering | "Raise the villas to 8 m, set the afternoon sun and render" | Live |
| 🏛️ | **Architecture objects**<br>inside Civil 3D 2026 and 2027 | Doors, windows, roofs and curtain walls, and reading walls and stairs | "Place doors and windows in the ground floor walls and list them in a table" | Live |
| 📄 | **DXF files**<br>with no program at all | Review, editing and PDF output | "Review the file and list the duplicate lines before delivery" | File |
| 🌍 | **QGIS** and any GIS | Plots, roads and buildings as layers with their data | "Review the plan and export it as a GeoPackage" | File |

### You drive, the tool does the work

| | Feature | What it means for you |
|:---:|---|---|
| ✋ | **You decide** | Before the first change the program asks you, waits for your yes and names the assistant that is asking. This covers the Civil 3D plugin's tools and the ArcGIS Pro tools |
| 📋 | **Every step in front of you** | A panel in Civil 3D shows the step it is on and its progress, and gives the reason when a step fails |
| ✅ | **Checked before you deliver** | It stops and tells you about a plot that is not closed, coordinates outside the area, or a sheet the paper would cut |
| 🔁 | **Change it and carry on** | Change the drawing, then renew the plan in ArcGIS Pro or Blender. Your colours, materials and data stay |
| 🔒 | **On your computer** | The link between the tool and your programs stays on your computer, protected by a secret token |

### From the first sketch to the last detail

The animation above is a neighbourhood of 54.7 feddan (0.23 km²) around a lake. The idea is Mohamed Nasrallah's, and Claude helped him carry it out and visualise it through this tool, in Civil 3D 2027 on a training site.

- **The plan, with AutoCAD tools:** streets, parks, 102 plots averaging 708.9 m², villas, apartment blocks, a mosque and a school.
- **The grading, with Civil 3D tools:** the first design had 80,477 m³ of cut and 159,289 m³ of fill. Lowering it by 36 cm gave 114,861 m³ of cut and 114,869 m³ of fill.
- **The fine grading:** profiles for 25 streets with longitudinal slopes from 0.31% to 2.18%, the entrance and finished floor level (FFL) of every villa, and a cross section from the road centreline to the building above the existing ground. Read back from the drawing, the levels at 43 street junctions agree within 0.1 mm.
- **The 3D view, in Blender and outside the tool:** the same coordinates, from a drone view of the whole site down to the levels at the entrance of one villa.

The layout coordinates were computed with Python code written by Claude, then drawn through the tool in 223 calls that took 195 seconds. The playback speed is adjusted for the explanation. [Full video in high quality, 2:37](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases/download/v0.0.6/demo-urban-cad-civil3d.mp4).

**Version: Alpha 0.1.1.** Fixes: Civil 3D no longer closes when the assistant's connection drops, Civil 3D starts instead of plain AutoCAD, the general tools work in that same Civil 3D, `c3d_doc_image` is no longer black, and `cad_batch` returns pictures. Please try it on a copy of your drawing, not on the original file, until its testing is complete.

[The full guide in English is below](#english)

---

<div dir="rtl">

## ماذا تقدم الأداة

كان العمل موزعًا على مشاريع مفتوحة المصدر، فجمعناها بفضل الله في خادم واحد، بمجموع 754 أداة:

| المجموعة | العدد | العمل |
|---|---|---|
| أدوات الأوتوكاد الأساسية | 264 | الرسم والتعديل والطبقات والأبعاد والبلوكات واللوحات والمراجعة، وتعمل أيضًا على ملفات DXF دون فتح الأوتوكاد |
| أدوات `civil_` | 18 | أساسيات Civil 3D دون تركيب الإضافة: الأسطح والحفر والردم والمحاور والقطاعات ونقاط الرفع |
| أدوات `c3d_` | 256 | الأسطح والمحاور والقطاعات والشبكات والتسويات والمناسيب والتوقيع وتقسيم الأراضي والكميات |
| أدوات `acad_` و`aca_` | 182 | المجسمات والبلوكات ومعالجة النوافذ المنبثقة، وعناصر AutoCAD Architecture من جدران وأبواب وشبابيك وأسقف |
| أدوات `blender_` | 17 | العمل داخل Blender المفتوح: نقل المخطط إليه، والخامات والشمس والكاميرا، والاستيراد والتصدير والرندر |
| أدوات `arcgis_` | 17 | العمل داخل ArcGIS Pro المفتوح: نقل المخطط إليه، والتلوين والاستعلام وتعديل البيانات والتحليل واللوحات والتصدير |

لا يحتاج المساعد إلى قراءة الأدوات كلها، فهو يبحث عن الأداة المناسبة بالعربية أو بالإنجليزية ثم يستخدمها.

### من الرسم إلى Blender

طريقتان، وكلتاهما بالمتر وبإحداثيات الرسم نفسها: أرض بمناسيبها، ومبانٍ بارتفاعاتها، وطرق ومسطحات خضراء ومياه وأشجار.

- **داخل Blender المفتوح أمامك:** أداة `blender_plan_import` تضع المخطط في المشهد الحالي. وإذا عدّلت الرسم فأعد الطلب، فتتجدد مجموعة المخطط وحدها وتبقى خامات مبانيها وباقي المشهد كما هو. وباقي أدوات `blender_` للخامات والإضاءة والكاميرا والرندر والتصدير.
- **ملف جاهز:** أداة `drawing_export_blender` تكتب ملف `.blend` دون فتح Blender، أو ملف `.json` ببيانات المشهد دون Blender أصلًا.

المناسيب من سطح مفتوح في Civil 3D، أو من نقاط منسوبية تعطيها للأداة، وبدونهما تكون الأرض مستوية. والنتيجة نموذج كتل بخامات بسيطة، والرسم نفسه لا يتغير. وتذكر الأداة ما خمنته من أسماء الطبقات، وما تركته ولماذا.

مثال على الطلب: «انقل المخطط إلى Blender على سطح التصميم، والفيلات بارتفاع 8 متر، ولون الواجهات حجري، والشمس وقت العصر، واعمل رندر».

### من الرسم إلى ArcGIS Pro أو QGIS

أداة `drawing_export_gis` تكتب المخطط طبقات GIS في ملف واحد (GeoPackage) يفتحه ArcGIS Pro و QGIS مباشرة: القطع والمباني والطرق والأرصفة والمناطق الخضراء والمياه والأشجار. مع كل عنصر مساحته ومحيطه وطبقته في الكاد، ومع كل قطعة النص المكتوب داخلها، مثل رقم القطعة.

- **مراجعة قبل التصدير:** تتوقف إذا وجدت قطعة غير مغلقة أو قطعتين متداخلتين أو حدًّا يقطع نفسه، وتذكر العنصر ومكانه.
- **الإحداثيات:** تحدد نظام الإحداثيات برقم EPSG، مثل 32637 أو 9357، وترفض الأداة الرسم إذا كان خارج منطقته. وتعطيك خط الطول والعرض لتتأكد من المكان، لأن خطأ رقم الزون لا يظهر وحده.
- لا تقرأ قطع Civil 3D من نوع Parcel، بل حدودها المرسومة Polyline.

مثال على الطلب: «راجع المخطط ثم صدّره إلى ArcGIS بنظام KSA-GRF17 UTM 37N، والقطع على طبقة PLOTS».

#### العمل داخل ArcGIS Pro المفتوح (3.3 أو أحدث)

- `arcgis_plan_import` ينقل المخطط من الأوتوكاد أو السيفيل إلى المشروع المفتوح بطبقاته وألوانه، ويضع الخريطة على نظام المخطط بدل Web Mercator. وإذا عدّلت الرسم فاطلب التجديد: تتبدل العناصر، وتبقى ألوانك والحقول التي أضفتها، مثل استعمال الأرض.
- باقي أدوات `arcgis_`: التلوين حسب حقل، والكتابة على القطع، والاستعلام والمساحات حسب الاستعمال، والتحليل (Buffer و Clip والقطع القريبة من خدمة وغيرها)، ولوحة كاملة بعنوان ومفتاح ومقياس رسم وسهم شمال، وتصديرها PDF أو صورة، وتصدير الطبقات إلى Shapefile و GeoJSON و Excel و DWG.
- **تعديل البيانات على خطوتين:** يعرض عدد الصفوف وقيمها الحالية أولًا، ثم يعدّل بعد موافقتك، ويحفظ القيم القديمة للتراجع. ولا يعدّل الأشكال ولا طبقات الويب.
- يسألك ArcGIS Pro مرة واحدة لكل مشروع ولكل مساعد قبل أول تعديل. والاتصال داخل جهازك فقط وبرمز سري.

مثال على الطلب: «انقل المخطط إلى ArcGIS، ولوّن القطع حسب الاستعمال، واعمل لوحة A3 وصدّرها PDF».

### متابعة المساعد وفحص اللوحات

- **لوحة المتابعة داخل Civil 3D 2026 و 2027:** تفتح وحدها عند أول عمل للمساعد، وتعرض اسمه والخطوة الجارية ونسبة التنفيذ والوقت وما فشل وسببه، لكل أدوات الأداة وليس أدوات الإضافة فقط. إذا أغلقتها فأعدها بالأمر `MCPPANEL`. ومنها زر يفتح سجل التعديلات، وفيه اسم المساعد مع كل تعديل يمر بالإضافة.
- **فحص اللوحة قبل الطباعة:** أداة `layout_check` تكشف ما تقطعه حافة الورقة، والنصوص المتداخلة، والـ Viewports المتداخلة. وتتوقف الطباعة إلى PDF عند وجود مشكلة حتى تُصلح أو توافق عليها.

## المتطلبات

| الأدوات | البرنامج المطلوب |
|---|---|
| الأدوات الأساسية (264) | أي إصدار من AutoCAD من 2013 إلى 2027 على Windows، ومنها Civil 3D |
| الأدوات الأساسية على ملفات DXF | لا يلزم أي برنامج |
| أدوات `civil_` (18) | أي إصدار من Civil 3D من 2013 إلى 2027 |
| أدوات `c3d_` و`acad_` و`aca_` (438) | Civil 3D إصدار 2026 أو 2027 |
| أدوات `blender_` (17) | Blender إصدار 4.2 أو أحدث ومعه إضافة الأداة. وهي اختيارية |
| أدوات `arcgis_` (17) | ArcGIS Pro إصدار 3.3 أو أحدث ومعه إضافة الأداة. وهي اختيارية، ولا تظهر على جهاز ليس عليه ArcGIS Pro |

- إذا كان لديك إصدار أقدم من 2026 فاترك خطوة تركيب الإضافة، واكتفِ بخطوة ربط المساعد. تظهر لك الأدوات الأساسية وأدوات `civil_`.
- إذا كان على جهازك أكثر من إصدار، فالأداة تتصل بالإصدار المفتوح. ولتثبيت إصدار بعينه أضف `CAD_VERSION` بقيمة السنة في خانة `env`، مثل `2013` أو `2024`.
- نظام Windows 10 أو أحدث.
- برنامج [uv](https://docs.astral.sh/uv/) وبرنامج [Git](https://git-scm.com/)، لمن يركّب خطوة بخطوة فقط. التركيب برسالة واحدة لا يحتاج إليهما.

## التحديثات

- **يخبرك المساعد وحده:** تسأل الأداة GitHub مرة في اليوم عن إصدار جديد. وإذا وجدته يقول لك المساعد: «نصرالله حدّث الأداة إلى الإصدار كذا»، مع الجديد في نقاط سريعة.
- **ويحدّثها بعد موافقتك:** ينزّل ملف التركيب من صفحة الإصدارات ويطابقه بالبصمة المسجلة على GitHub، ثم يحدّث الأداة والإضافات معًا. وإذا كان Civil 3D أو Blender مفتوحًا يطلب منك حفظ عملك وإغلاقه أولًا، ولا يغلقه بنفسه.
- **ولا يُرسل شيئًا عنك أو عن رسوماتك.** ولإيقاف السؤال اليومي ضع `UPDATE_CHECK=off` في إعدادات الأداة.
- يعمل هذا من الإصدار 0.1.0. من عنده إصدار أقدم يرسل رسالة التركيب مرة واحدة.

## طريقة التركيب خطوة بخطوة

**أولًا: الإضافة داخل Civil 3D**

1. حمّل الملف `civil3d-plugin-0.1.1.zip` من [صفحة الإصدارات](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases) وفك ضغطه.
2. أغلق Civil 3D، ثم شغّل الأمر التالي من داخل المجلد:

</div>

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

<div dir="rtl">

3. افتح Civil 3D واكتب الأمر `MCPSTATUS` للتأكد من عمل الإضافة.

إذا كانت لديك نسخة سابقة فإن الأمر ينقلها إلى مجلد احتياطي ولا يحذفها. وللإزالة أضف `-Uninstall` إلى الأمر نفسه.

**ثانيًا: ربط المساعد**

شغّل هذا الأمر مرة واحدة قبل الربط. ينزل المكتبات (أكثر من 50 ميجابايت) ويفحص الجهاز، وقد يستغرق عدة دقائق حسب سرعة الإنترنت. إذا تركت هذه الخطوة فقد يقطع المساعد الاتصال في أول تشغيل قبل أن يكتمل التنزيل:

</div>

```powershell
uvx --from "urban-cad-gis-mcp[com,pdf,office,gis] @ git+https://github.com/nasr95/Urban-CAD-GIS-MCP@v0.1.1" autocad-mcp doctor
```

<div dir="rtl">

ثم في Claude Code:

</div>

```powershell
claude plugin marketplace add nasr95/Urban-CAD-GIS-MCP
```

```powershell
claude plugin install urban-cad-gis-mcp@urban-cad-gis
```

<div dir="rtl">

في Claude Desktop أو أي برنامج آخر يدعم MCP، أضف ما يلي إلى ملف الإعدادات:

</div>

```json
{
  "mcpServers": {
    "urban-cad-gis": {
      "command": "uvx",
      "args": [
        "--from",
        "urban-cad-gis-mcp[com,pdf,office,gis] @ git+https://github.com/nasr95/Urban-CAD-GIS-MCP@v0.1.1",
        "autocad-mcp"
      ],
      "env": { "DISCOVERY_MODE": "search" }
    }
  }
}
```

<div dir="rtl">

**ثالثًا: الإضافة داخل Blender (اختيارية)**

1. حمّل الملف `blender-addon-0.1.1.zip` من [صفحة الإصدارات](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases) ولا تفك ضغطه.
2. في Blender: Edit ثم Preferences ثم Add-ons، ومن السهم أعلى اليمين اختر Install from Disk وحدد الملف.
3. في نافذة 3D View اضغط حرف N، وستجد تبويب CAD link مكتوبًا فيه أن الاتصال يعمل.

الاتصال داخل جهازك فقط وبرمز سري. وتشغيل كود Python الذي يكتبه المساعد مغلق، ولا يُفتح إلا بزر من هذا التبويب، ويُغلق وحده عند إعادة تشغيل Blender.

**رابعًا: الإضافة داخل ArcGIS Pro 3.3 أو أحدث (اختيارية)**

حمّل الملف `arcgis-addin-0.1.1.esriAddinX` من [صفحة الإصدارات](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases) وافتحه بضغطتين، ثم Install Add-In، وأعد فتح ArcGIS Pro. في تبويب Add-In تجد زر Assistant link يعرض حالة الاتصال ويسحب الأذونات.

## أمثلة على الطلبات

اكتب طلبك بالعربية وبالأرقام الواضحة، واذكر اسم الطبقة أو العنصر إن أمكن. الأمثلة التي تحتاج إلى Civil 3D 2026 أو 2027 مع الإضافة عليها علامة (س).

**المخططات العامة**

- «اعرض ملخص الرسم المفتوح وعدد العناصر في كل طبقة».
- «رتّب الطبقات: الطرق والقطع والأرصفة والمناطق الخضراء، كل واحدة بلون وسماكة خط».
- «ضع الأبعاد على حدود المخطط كلها بمقياس 1:500».
- «راجع الرسم واذكر الخطوط المكررة والمضلعات غير المغلقة قبل التسليم».
- «جهّز لوحة A1 بمقياس 1:1000 واطبعها PDF».
- «اعمل جدولًا بمساحات استعمالات الأراضي ونسبة كل استعمال من المساحة الكلية».

**تقسيم الأراضي**

- «قسّم هذا البلوك إلى 12 قطعة متساوية المساحة على الشارع الجنوبي» (س).
- «قسّم الأرض إلى صفين ظهرًا لظهر، وعرض الواجهة 20 مترًا» (س).
- «قسّم الأرض إلى قطع بمساحة 600 متر مربع، ورقّمها، واعرض جدول المساحات» (س).
- «ارسم الارتدادات: أمامي 4 أمتار، وجانبي 2 متر، وخلفي 3 أمتار» (س).
- «اكتب أبعاد كل قطعة ومساحتها داخلها، وأخرج تقريرًا بالقطع المخالفة للحد الأدنى» (س).
- «ارسم شطفات الزوايا عند تقاطع الشوارع، وأنصاف أقطار الأرصفة 8 أمتار» (س).

**تنسيق المواقع**

- «وزّع أشجارًا كل 6 أمتار على طول الممر، بإزاحة 1.5 متر عن حافة الرصيف».
- «ارسم ممر مشاة بعرض 3 أمتار على هذا المسار، مع بردورة على الجانبين».
- «احسب مساحة المسطحات الخضراء والأرصفة والمواقف، كل واحدة وحدها».
- «احصر الأشجار والشجيرات في جدول حسب النوع والعدد».
- «هشّر مناطق الزراعة والبلاط بأنماط مختلفة، واعمل مفتاحًا للرسم».
- «طبّق مواد الأرضيات على المساحات المحددة، وأخرج جدول الكميات» (س).
- «أخرج إحداثيات التوقيع للأشجار وأعمدة الإنارة في ملف CSV» (س).

**التسوية والمناسيب (Grading)**

- «أنشئ سطحًا من نقاط الرفع، وارسم خطوط الكنتور كل نصف متر» (س).
- «راجع ميول الساحة، واذكر الأماكن الأقل من 1% أو الأكبر من 5%» (س).
- «اضبط ميل هذا الممر على 2% ناحية غرفة التفتيش، واكتب المناسيب عند نقاط الكسر» (س).
- «صمّم منحدرًا لذوي الإعاقة بين المنسوبين 101.20 و101.80 بميل لا يزيد على 8%» (س).
- «احسب عدد درجات السلم وارتفاعها بين هذين المنسوبين» (س).
- «احسب كميات الحفر والردم بين السطح الطبيعي وسطح التصميم» (س).
- «اقترح منسوبًا مناسبًا لهذه القطعة يوازن بين الحفر والردم» (س).
- «أين تتجمع مياه الأمطار في هذا الموقع، وما مسارها؟» (س).

**Civil 3D من 2013 إلى 2027 دون الإضافة**

- «أنشئ سطحًا باسم EG من هذه النقاط، وأضف إليه خطوط الكسر وحدود الموقع».
- «احسب الحفر والردم بين السطح EG والسطح FG».
- «اذكر منسوب السطح EG عند هذه الإحداثيات».
- «حوّل هذا الخط إلى محور طريق باسم Road، واعمل له قطاع الأرض الطبيعية من السطح EG».
- «ارسم قطاع التصميم للمحور Road بهذه المحطات والمناسيب».
- «أعطني إحداثيات التوقيع على المحور Road كل 20 مترًا، بإزاحة 3 أمتار يمينًا».
- «أضف نقاط الرفع هذه بأوصافها، ثم اعرض قائمة النقاط».

**الإظهار في Blender (مع إضافة Blender)**

- «انقل المخطط المفتوح إلى Blender على سطح التصميم FG، والعمارات بارتفاع 15 مترًا».
- «عدّلت القطع في الرسم، جدّد المخطط في Blender».
- «اجعل واجهات طبقة VILLAS بلون حجري، والأسقف أفتح».
- «ضع الشمس من الجنوب الغربي بارتفاع 25 درجة، واضبط الكاميرا على الحي كله، واعمل رندر 1920 في 1080».

**الطرق والشبكات**

- «أنشئ محور الطريق من هذه النقاط بنصف قطر 30 مترًا، وارسم القطاع الطولي» (س).
- «راجع تعارض شبكة الصرف مع شبكة المياه» (س).
- «تأكد من دوران سيارة الإطفاء في هذا التقاطع» (س).

## مهارات جاهزة للمخططات والتسوية

المهارة دليل عمل يقرؤه المساعد قبل أن يبدأ، فيعرف ترتيب الخطوات وما يسأل عنه وما يراجعه. وقد كتبتها من خبرة العمل في التقسيم والتسوية:

| المهارة | ماذا تغطي |
|---|---|
| `land-subdivision` | تقسيم الأرض: المدخلات، الشوارع والبلوكات، القطع، الارتدادات، المراجعة والجداول |
| `site-grading` | التسوية: فكرة الصرف أولًا، مناسيب الشوارع والقطع، الساحات والسلالم والرامبات والحوائط، تصريف المطر، الحفر والردم |
| `site-plan-review` | مراجعة مخطط قائم دون تعديله، مع جدول حدود الميول ومصدر كل رقم |

مثال: «استخدم مهارة site-grading وابدأ معي تسوية هذا الموقع».

الأرقام في المهارات للاسترشاد، والمرجع هو كود المشروع واشتراطات الجهة المختصة. وخطوات المهارات **لم تُجرب كاملة** داخل Civil 3D بعد.

## الأمانة وأمان الاستخدام

- يسألك Civil 3D مرة واحدة قبل أول تعديل على كل رسم، باسم المساعد الذي يطلب التعديل، والموافقة له وحده. ويمكن سحب الإذن بالأمر `MCPREVOKE`.
- إذا انتقلت إلى رسم آخر أثناء العمل توقفت أدوات الإضافة عن التعديل حتى تؤكد الرسم المقصود.
- الاتصال داخل جهازك فقط، وبرمز سري خاص بحسابك.
- الأدوات التي تشغل أي كود أو أمر دون قيد في مشروع Nodal لم نضفها.
- في Blender: الاتصال داخل الجهاز وبرمز سري جديد في كل تشغيل، وكود Python مغلق حتى تفتحه بنفسك. ولم نأخذ من المشروع الأصلي خدمات التنزيل والتوليد ولا جمع بيانات الاستخدام.
- للقراءة فقط دون أي تعديل: أضف `CIVIL3D_MCP_READ_ONLY` بقيمة `1` في خانة `env`.

## ما تم اختباره وما لم يكتمل

| ما تم | النتيجة |
|---|---|
| اختبارات الخادم الآلية | نجح 8138 اختبارًا من 8139 بإصدارات المكتبات المثبتة في `uv.lock`، والباقي عبارة بحث معروف أنها غير مدعومة بعد |
| بناء الإضافة لإصداري 2026 و2027 | تم |
| اختبارات أكواد الإضافة | نجحت كلها، وعددها 62 |
| التشغيل داخل Civil 3D 2027 | نجح تشغيل 47 أداة على رسم فارغ: أسطح ومحور وقطاع وتقسيم أرض ومجسم وفراغ وبلاطة وتراجع |
| أدوات `civil_` داخل Civil 3D 2027 | نجحت كلها، وعددها 18، وطابقت كميات الحفر والردم الحساب اليدوي. قائمة القطع جُربت على رسم ليس فيه قطع |
| أدوات `civil_` داخل Civil 3D 2026 | نجحت كلها، وعددها 18، داخل دفعات `cad_batch`. وعند فشل خطوة رجع الرسم كما كان. قائمة القطع جُربت على رسم ليس فيه قطع |
| نقل المخطط إلى Blender من Civil 3D 2026 | نجح بمناسيب سطح مفتوح، ومناسيب المباني طابقت المحسوبة. وجُرب على مخطط الحي كاملًا (126 مبنى) بأرض مستوية |
| أدوات `blender_` داخل Blender 5.3 | نجحت كلها، وعددها 17، بمخطط من ملف DXF. ولم تُجرب على إصدارات Blender الأقدم، ولا بنقل مباشر من Civil 3D مفتوح |
| أدوات `civil_` داخل Civil 3D من 2013 إلى 2025 | **لم تُجرب بعد**، وهي تستخدم واجهة COM التي توفرها Autodesk في هذه الإصدارات |
| الإضافة داخل Civil 3D 2026 | **لم تُجرب بعد** |
| التحميل التلقائي بعد التركيب | تم داخل Civil 3D 2026، **ولم يُجرب بعد في 2027** |
| أدوات `arcgis_` | جُربت كلها داخل ArcGIS Pro 3.7 على مشروع تجريبي. الإضافة مبنية على مكتبات 3.3، **ولم تُجرب داخل 3.3 إلى 3.6** |
| لوحة المتابعة ورسالة الإذن باسم المساعد داخل Civil 3D | اختباراتها الآلية ناجحة، **ولم تُراجع داخل البرنامج نفسه بعد** |
| إصدارات AutoCAD الأقدم من 2013 إلى 2025 | الكود مجهز لها واختباراته الآلية ناجحة، **ولم تُجرب داخل البرنامج نفسه بعد** |
| باقي أدوات الإضافة | لم تُجرب واحدة واحدة داخل البرنامج |

لهذا السبب سميناها ألفا، ونرجو ممن يجربها أن يخبرنا بالنتيجة.

وفي حال ظهور أي خطأ نرجو كتابته في [صفحة الملاحظات](https://github.com/nasr95/Urban-CAD-GIS-MCP/issues) مع إصدار البرنامج ونص الرسالة.

## المقارنة مع المشاريع الأصلية

| | AutoCAD MCP Pro 1.9 | Civil 3D MCP 1.5 | Nodal 0.3.3 | هذه الأداة |
|---|---|---|---|---|
| عدد الأدوات | 260 | 255 | 185 | 754 |
| العمل على DXF دون أوتوكاد | نعم | لا | لا | نعم |
| أدوات Civil 3D | لا | نعم | جزئيًا | نعم |
| أدوات AutoCAD Architecture | لا | لا | نعم | نعم |
| نقل المخطط إلى Blender والعمل داخله | لا | لا | لا | نعم |
| البحث عن الأدوات بالعربية | لا | لا | لا | نعم |
| خادم واحد وإضافة واحدة | خادم فقط | نعم | نعم | نعم |

## التواصل

- الاسم: محمد محمود نصرالله
- البريد: nasrallah1995@outlook.com
- الحساب على GitHub: [nasr95](https://github.com/nasr95)
- LinkedIn: [nasr95](https://www.linkedin.com/in/nasr95/)
- موقعي ومعرض أعمالي: [nasrallah-portfolio.pages.dev](https://nasrallah-portfolio.pages.dev)
- صفحة الأداة على [Glama](https://glama.ai/mcp/servers/nasr95/Urban-CAD-GIS-MCP): لتصفح الأدوات قبل التثبيت

الأداة مجانية ومتاحة للجميع، وتفاصيل الرخص في ملف [NOTICE](NOTICE). ولا علاقة لها بشركة Autodesk ولا بمؤسسة Blender.

نسأل الله أن ينفع بها وأن يجعلها خالصة لوجهه الكريم، والله ولي التوفيق.

</div>

---

<a id="english"></a>

# Urban CAD-GIS MCP: the guide in English

## What it does

The work was spread over open source projects. They are brought together here in one server, with 754 tools:

| Group | Tools | Work |
|---|---|---|
| AutoCAD core tools | 264 | Drawing, editing, layers, dimensions, blocks, layouts and review. They also work on DXF files without AutoCAD |
| `civil_` tools | 18 | Civil 3D basics without the plugin: surfaces, cut and fill, alignments, profiles and survey points |
| `c3d_` tools | 256 | Surfaces, alignments, profiles, pipe networks, grading, levels, setting out, land subdivision and quantities |
| `acad_` and `aca_` tools | 182 | Solids, blocks, dialog handling, and AutoCAD Architecture walls, doors, windows and roofs |
| `blender_` tools | 17 | Work in the Blender you have open: the plan, materials, sun, camera, import, export and rendering |
| `arcgis_` tools | 17 | Work in the ArcGIS Pro you have open: bring the plan in, colours, queries, attribute edits, analysis, sheets and export |

The assistant does not read every tool. It searches for the right one in Arabic or English, then uses it.

### From the drawing to Blender

There are two ways. Both are in metres and on the drawing's own coordinates: the ground at its levels, buildings with their heights, roads, green areas, water and trees.

- **In the Blender you have open:** `blender_plan_import` puts the plan in the current scene. Ask again after you change the drawing: only the plan's collection is renewed, and its buildings keep the materials you gave them. The other `blender_` tools set materials, light and camera, render and export.
- **As a file:** `drawing_export_blender` writes a `.blend` file without opening Blender, or a `.json` file with the scene data and no Blender at all.

The levels come from a surface open in Civil 3D or from spot levels you give. Without them the ground is flat. The result is a massing model with plain materials, and the drawing is not changed. The tool says what it guessed from the layer names, and what it left out and why.

Ask for example: "Take the plan into Blender on the design surface, with the villas 8 m high and stone-coloured walls, set an afternoon sun and render it".

### From the drawing to ArcGIS Pro or QGIS

`drawing_export_gis` writes the plan as GIS layers in one file (GeoPackage) that ArcGIS Pro and QGIS open directly: plots, buildings, roads, paving, green, water and trees. Each feature keeps its area, perimeter and CAD layer, and each plot the text written inside it, such as its number.

- **A review first:** it stops at a plot that is not closed, two plots that overlap or an outline that crosses itself, and names the object and its place.
- **Coordinates:** you name the system by its EPSG number, such as 32637 or 9357, and a drawing outside its area is refused. It gives you the latitude and longitude to confirm, because a wrong UTM zone does not show by itself.
- Civil 3D Parcel objects are not read, only outlines drawn as polylines.

#### Working in the open ArcGIS Pro (3.3 or later)

- `arcgis_plan_import` brings the AutoCAD or Civil 3D plan into the open project with its layers and colours, and puts the map on the plan's system in place of Web Mercator. After a change in the drawing ask to renew it: the features are replaced, and your colours and the fields you added, such as land use, stay.
- The other `arcgis_` tools: colours by a field, labels on plots, queries and areas by land use, analysis (buffer, clip, plots near a service and more), a full sheet with title, legend, scale bar and north arrow, its export as a PDF or picture, and layers to Shapefile, GeoJSON, Excel and DWG.
- **Editing data takes two steps:** it shows how many rows and their present values first, changes them after your yes, and keeps the old values to go back to. Shapes and web layers are not edited.
- ArcGIS Pro asks you once for each project and assistant before the first change. The link stays on your computer and needs a secret token.

### Following the assistant, and checking sheets

- **A panel inside Civil 3D 2026 and 2027:** it opens at the assistant's first action and shows its name, the step it is on, the progress, the time, and what failed and why, for every tool and not only the plugin's. `MCPPANEL` opens it again. A button opens the edit log, which names the assistant beside every change made through the plugin.
- **Sheets before printing:** `layout_check` finds what the edge of the paper cuts, texts on each other and viewports on each other. Plotting to PDF stops at a problem until it is corrected or you agree to it.

## Requirements

| Tools | Program needed |
|---|---|
| Core tools (264) | Any AutoCAD from 2013 to 2027 on Windows, Civil 3D included |
| Core tools on DXF files | No CAD program |
| `civil_` tools (18) | Any Civil 3D from 2013 to 2027 |
| `c3d_`, `acad_` and `aca_` tools (438) | Civil 3D 2026 or 2027 |
| `blender_` tools (17) | Blender 4.2 or later with this tool's add-on. Optional |
| `arcgis_` tools (17) | ArcGIS Pro 3.3 or later with this project's add-in. Optional, and hidden on a computer without ArcGIS Pro |

- With a release older than 2026, skip the plugin step and only connect the assistant. The core tools and the `civil_` tools are then listed.
- With several releases on one computer, the tool connects to the one that is open. To keep to one release, set `CAD_VERSION` to its year under `env`, for example `2013` or `2024`.
- Windows 10 or later.
- [uv](https://docs.astral.sh/uv/) and [Git](https://git-scm.com/), only for the step by step installation. The one message needs neither.

## Install with one message

To install the tool on Windows, copy this message and send it to Claude Code or Codex on your computer:

```text
Install Urban CAD-GIS MCP for me automatically and do all the steps yourself. I agree to downloading and installing it.
Use this link, and add the MCP and the add-ons it needs:
https://github.com/nasr95/Urban-CAD-GIS-MCP
```

When it is done, restart the assistant, open a test drawing and ask for a summary of it.

<details>
<summary>Steps for the assistant (it reads and does them itself)</summary>

1. Download [Urban-Cad-Setup.cmd](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases/download/v0.1.1/Urban-Cad-Setup.cmd) to a temporary folder, run it from PowerShell and allow up to 15 minutes: `& .\Urban-Cad-Setup.cmd /quiet`
2. Do not install AutoCAD, Civil 3D or Blender themselves, and do not close any open program.
3. Code 0: done. Code 2: ask the user to close the programs it names, then run it again. Code 1: read the log file it names, and explain the missing step and its solution.
4. If you are not Claude or Codex, add the server command it printed to your own MCP settings, with `DISCOVERY_MODE=search`, and keep the existing settings.
5. Tell the user what was done, then ask them to restart the assistant.

</details>

<details>
<summary>What does it install?</summary>

| Found on the computer | What it installs |
|---|---|
| Any AutoCAD or Civil 3D from 2013 to 2027 | The tool itself; it connects to the release that is open |
| Civil 3D 2026 or 2027 | The Civil 3D plugin |
| Blender 4.2 or newer | The Blender add-on in every release found, enabled |
| ArcGIS Pro 3.3 or later | The ArcGIS Pro add-in. It shows after the program is opened again |
| Claude Desktop, Claude Code or Codex | The connection, after keeping a copy of the Claude Desktop and Codex settings |

It needs no Git, uv or administrator rights. Started from inside Claude Desktop, it may show a black window until it ends: it runs itself again outside the app's private folders, so that the programs can see the add-ons.

</details>

Without an assistant that runs commands, [download the same file](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases/download/v0.1.1/Urban-Cad-Setup.cmd), double-click it and press the button. The window is in Arabic. Windows may warn you because the file is not digitally signed, so download it from this page only.

### Updates

- **The assistant tells you by itself:** once a day the tool asks GitHub for a new release. When there is one, the assistant says that Nasrallah updated the tool, with what is new in short points.
- **It updates after your yes:** it downloads the setup file from the releases page, compares it with the fingerprint GitHub lists, and updates the server and the add-ons together. If Civil 3D or Blender is open it asks you to save your work and close it first, and never closes it itself.
- **Nothing about you or your drawings is sent.** `UPDATE_CHECK=off` in the tool's settings stops the daily question.
- This works from 0.1.0 on. With an earlier version, send the installation message once.

## Installation step by step

**1. The plugin inside Civil 3D**

Download `civil3d-plugin-0.1.1.zip` from the [releases page](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases) and unzip it. Close Civil 3D, then run this in the unzipped folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Open Civil 3D and type `MCPSTATUS` to check that the plugin is running. An earlier version is moved to a backup folder and is not deleted. To remove the plugin, add `-Uninstall` to the same command.

**2. The assistant**

Run this once before you connect the assistant. It downloads the libraries (more than 50 MB), checks the computer, and can take several minutes on a slow connection. Without it, the assistant may give up on the first start before the download ends:

```powershell
uvx --from "urban-cad-gis-mcp[com,pdf,office,gis] @ git+https://github.com/nasr95/Urban-CAD-GIS-MCP@v0.1.1" autocad-mcp doctor
```

Then, in Claude Code, run the two `claude plugin` commands shown in the Arabic section above. In Claude Desktop, or any other MCP client, add the JSON block shown above to its settings file.

**3. The add-on inside Blender (optional)**

Download `blender-addon-0.1.1.zip` from the [releases page](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases) and do not unzip it. In Blender open Edit, Preferences, Add-ons, choose Install from Disk in the arrow menu at the top right, and pick the file. In the 3D View press N: the CAD link tab shows that the link is on.

The link stays on your computer and uses a secret token. Running Python code that the assistant writes is off. Only a button in that tab allows it, and it is off again when Blender restarts.

To build the plugin yourself, run `scripts/plugin-build/bundle.ps1`. It uses the compiler that comes with AutoCAD, so Visual Studio is not needed.

**4. The add-in inside ArcGIS Pro 3.3 or later (optional)**

Download `arcgis-addin-0.1.1.esriAddinX` from the [releases page](https://github.com/nasr95/Urban-CAD-GIS-MCP/releases), double-click it and choose Install Add-In, then open ArcGIS Pro again. The Add-In tab has a button, Assistant link, that shows the state of the link and takes permissions back.

## Example requests

Give clear numbers, and name the layer or object when you can. Requests marked (C) need Civil 3D 2026 or 2027 with the plugin.

**Plans**

- "Show a summary of the open drawing and the number of objects on each layer."
- "Put dimensions on all plot boundaries at 1:500."
- "Check the drawing for duplicate lines and open polylines before I submit it."
- "Make a table of land use areas with the percentage of each."

**Land subdivision**

- "Split this block into 12 plots of equal area along the south street." (C)
- "Split the land into plots of 600 square metres, number them and make an area table." (C)
- "Draw the setbacks: 4 m front, 2 m sides, 3 m back." (C)

**Landscape**

- "Place trees every 6 m along the path, 1.5 m from the kerb."
- "Calculate the areas of lawn, paving and parking separately."
- "Count the trees and shrubs in a table by type."
- "Apply the paving materials to these areas and make a quantity table." (C)

**Grading**

- "Create a surface from the survey points and draw contours every half metre." (C)
- "Check the plaza slopes and list the places under 1% or over 5%." (C)
- "Design a ramp between levels 101.20 and 101.80 with a slope of 8% or less." (C)
- "Calculate cut and fill between the existing and the design surfaces." (C)
- "Where does rainwater collect on this site?" (C)

**Civil 3D 2013 to 2027 without the plugin**

- "Create a surface named EG from these points, then add the breaklines and the site boundary."
- "Calculate cut and fill between surfaces EG and FG."
- "Turn this polyline into an alignment named Road and make its ground profile from EG."
- "Give me coordinates every 20 m along Road, 3 m to the right, for setting out."

**Visualisation in Blender (with the Blender add-on)**

- "Take the open plan into Blender on the design surface FG, with the apartment blocks 15 m high."
- "I changed the plots in the drawing. Renew the plan in Blender."
- "Put the sun in the south west at 25 degrees, frame the whole neighbourhood and render it at 1920 by 1080."

**Roads and networks**

- "Create the road alignment from these points with a 30 m radius and draw its profile." (C)
- "Check that a fire truck can turn at this junction." (C)

## Ready skills for site plans and grading

A skill is a working guide the assistant reads before it starts, so it knows the order of the steps, what to ask and what to check. They come from working experience in subdivision and grading:

| Skill | What it covers |
|---|---|
| `land-subdivision` | Inputs, streets and blocks, plots, setbacks, checks and tables |
| `site-grading` | Drainage concept first, street and plot levels, plazas, stairs, ramps and walls, storm water, cut and fill |
| `site-plan-review` | Reviewing an existing plan without changing it, with a table of slope limits and the source of each number |

Example: "Use the site-grading skill and start grading this site with me."

The numbers in the skills are guidance. The project's code and the authority's requirements come first. The full steps of the skills **have not been run** inside Civil 3D yet.

## Safety

- Civil 3D asks you once before the first change to each drawing. It names the assistant that asks, and your yes is for that one only. `MCPREVOKE` takes the permission back.
- If you switch to another drawing during the work, the plugin tools stop editing until you confirm the drawing.
- The connection stays on your computer and uses a private token.
- The unrestricted code and command tools of the Nodal project are left out.
- In Blender the link stays on your computer with a new token at every start, and Python code is off until you allow it. The original project's download and generation services and its usage data are left out.
- For reading only, set `CIVIL3D_MCP_READ_ONLY` to `1` under `env`.

## What was tested and what is not complete

| Item | Result |
|---|---|
| Automated server tests | 8138 of 8139 passed with the library versions in `uv.lock`. The other one is a search phrase known to be missing |
| Plugin build for 2026 and 2027 | Done |
| Plugin code tests | All 62 passed |
| Running inside Civil 3D 2027 | 47 tools worked on an empty drawing: surface, alignment, profile, land subdivision, solid, space, slab and undo |
| `civil_` tools inside Civil 3D 2027 | All 18 worked, and cut and fill matched the hand calculation. The parcel list was tried on a drawing without parcels |
| `civil_` tools inside Civil 3D 2026 | All 18 worked, inside `cad_batch` batches. When a step failed, the drawing went back to what it was. The parcel list was tried on a drawing without parcels |
| The plan to Blender, from Civil 3D 2026 | Worked with the levels of an open surface, and the building levels matched the computed ones. Also tried on the whole neighbourhood plan (126 buildings) with a flat ground |
| `blender_` tools inside Blender 5.3 | All 17 worked, with a plan from a DXF file. Not tried on older Blender releases, nor straight from an open Civil 3D |
| `civil_` tools inside Civil 3D 2013 to 2025 | **Not tried yet**. They use the COM interface Autodesk ships with those releases |
| The plugin inside Civil 3D 2026 | **Not tried yet** |
| Automatic loading after the installation | Done in Civil 3D 2026, **not tried yet in 2027** |
| `arcgis_` tools | All tried inside ArcGIS Pro 3.7 on a scratch project. The add-in is built on the 3.3 libraries, **not tried inside 3.3 to 3.6** |
| The panel, and the question that names the assistant, inside Civil 3D | Their automated tests pass, **not looked at inside the program yet** |
| AutoCAD 2013 to 2025 | The code supports them and its automated tests pass. **Not tried inside these releases yet** |
| The other plugin tools | Not tried one by one inside the program |

This is why we call it an alpha. If you try it, please tell us the result.

If you meet an error, please report it on the [issues page](https://github.com/nasr95/Urban-CAD-GIS-MCP/issues) with your program version and the text of the message.

## More documentation

- [Core AutoCAD tools and all settings](docs/autocad-core.md)
- [Civil 3D tools, from the original project](docs/upstream/civil3d-mcp/README-1.5.0.md)
- [Block and drafting lessons, from the Nodal project](docs/upstream/nodal-acadmcp/block-authoring-lessons.md)
- [Changes in this tool](CHANGELOG.md)
- [Archive: history of the original projects](docs/upstream/README.md)

## Credits and licence

This project is built on [AutoCAD MCP Pro](https://github.com/U-C4N/Autocad-MCP) (MIT), [Civil 3D MCP](https://github.com/ctrlxbruce/Autocad-Civil3D-MCP) (MIT), [Nodal.AcadMcp](https://github.com/ed-fos/autocad-mcp) (Apache 2.0) and [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) 2.3.4 (MIT). We thank their authors. The details are in [NOTICE](NOTICE).

## Contact

- Name: Mohamed Mahmoud Nasrallah
- Email: nasrallah1995@outlook.com
- GitHub: [nasr95](https://github.com/nasr95)
- LinkedIn: [nasr95](https://www.linkedin.com/in/nasr95/)
- Portfolio: [nasrallah-portfolio.pages.dev](https://nasrallah-portfolio.pages.dev)
- Tool page on [Glama](https://glama.ai/mcp/servers/nasr95/Urban-CAD-GIS-MCP): browse the tools before you install

The tool is free for everyone. It is not affiliated with Autodesk or the Blender Foundation.
