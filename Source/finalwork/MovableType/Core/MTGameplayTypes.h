#pragma once

#include "CoreMinimal.h"
#include "MTGameplayTypes.generated.h"

UENUM(BlueprintType)
enum class EMTCharType : uint8
{
	None	UMETA(DisplayName = "无"),
	Bridge	UMETA(DisplayName = "桥"),
	Lift	UMETA(DisplayName = "升"),
	Heavy	UMETA(DisplayName = "重"),
	Seal	UMETA(DisplayName = "印")
};

UENUM(BlueprintType)
enum class EMTGameFlowState : uint8
{
	MainMenu	UMETA(DisplayName = "主界面"),
	Playing		UMETA(DisplayName = "游玩中"),
	Paused		UMETA(DisplayName = "已暂停"),
	Victory		UMETA(DisplayName = "已通关")
};

namespace MTCharMeta
{
	inline FString GetGlyphString(EMTCharType CharType)
	{
		switch (CharType)
		{
		case EMTCharType::Bridge: return TEXT("桥");
		case EMTCharType::Lift:   return TEXT("升");
		case EMTCharType::Heavy:  return TEXT("重");
		case EMTCharType::Seal:   return TEXT("印");
		default:                  return TEXT("空");
		}
	}

	inline FString GetTitleString(EMTCharType CharType)
	{
		switch (CharType)
		{
		case EMTCharType::Bridge: return TEXT("【桥】横跨断水");
		case EMTCharType::Lift:   return TEXT("【升】托举登高");
		case EMTCharType::Heavy:  return TEXT("【重】镇石启门");
		case EMTCharType::Seal:   return TEXT("【印】排版成篇");
		default:                  return TEXT("空手");
		}
	}

	inline FText GetTitleText(EMTCharType CharType)
	{
		return FText::FromString(GetTitleString(CharType));
	}

	inline FLinearColor GetAccentColor(EMTCharType CharType)
	{
		switch (CharType)
		{
		case EMTCharType::Bridge: return FLinearColor(0.74f, 0.24f, 0.17f, 1.0f); // 朱砂红
		case EMTCharType::Lift:   return FLinearColor(0.20f, 0.56f, 0.49f, 1.0f); // 黛青玉
		case EMTCharType::Heavy:  return FLinearColor(0.78f, 0.58f, 0.24f, 1.0f); // 鎏金褐
		case EMTCharType::Seal:   return FLinearColor(0.86f, 0.22f, 0.16f, 1.0f); // 印泥朱红
		default:                  return FLinearColor(0.85f, 0.82f, 0.76f, 1.0f); // 宣纸白
		}
	}

	inline FText GetRoomTitle(int32 RoomIndex)
	{
		switch (RoomIndex)
		{
		case 1:  return FText::FromString(TEXT("第一室 · 初印成桥"));
		case 2:  return FText::FromString(TEXT("第二室 · 登阁飞虹"));
		case 3:  return FText::FromString(TEXT("第三室 · 镇石启阁"));
		case 4:  return FText::FromString(TEXT("第四室 · 连环拆印"));
		case 5:  return FText::FromString(TEXT("第五室 · 排版成篇"));
		default: return FText::FromString(TEXT("古阁印院"));
		}
	}
}
