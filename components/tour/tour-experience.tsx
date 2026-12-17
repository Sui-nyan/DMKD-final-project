"use client";

import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import ArrowBackRoundedIcon from "@mui/icons-material/ArrowBackRounded";
import ChatBubbleOutlineRoundedIcon from "@mui/icons-material/ChatBubbleOutlineRounded";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Drawer from "@mui/material/Drawer";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import { SceneNavigation } from "./scene-navigation";
import { ChatConversation } from "@/components/chat/chat-conversation";
import {
  createChatId,
  getActiveChatId,
  isValidChatId,
  setActiveChatId,
} from "@/components/chat/chat-persistence";
import { LinkButton } from "@/components/link-button";
import type { AppLocale } from "@/i18n/routing";
import {
  buildTourUrl,
  getShowroomScene,
  type ShowroomTour,
  withLocalePath,
} from "@/lib/kg/showrooms";

export type TourExperienceProps = {
  locale: AppLocale;
  tour: ShowroomTour;
  initialChatId?: string;
  initialSceneId?: string;
  initialChatOpen?: boolean;
};

const subscribeHydration = () => () => {};
const getClientSnapshot = () => true;
const getServerSnapshot = () => false;

export function TourExperience(props: TourExperienceProps) {
  // Storage access is only safe after hydration, so the interactive viewer
  // mounts with the tab's real conversation state.
  const hydrated = useSyncExternalStore(
    subscribeHydration,
    getClientSnapshot,
    getServerSnapshot,
  );

  if (!hydrated) {
    return (
      <Box
        component="main"
        aria-busy="true"
        sx={{ position: "fixed", inset: 0, bgcolor: "#0b0d10" }}
      />
    );
  }

  return <TourExperienceClient {...props} />;
}

function TourExperienceClient({
  locale,
  tour,
  initialChatId,
  initialSceneId,
  initialChatOpen = false,
}: TourExperienceProps) {
  const t = useTranslations("Tour");
  const validInitialScene = getShowroomScene(tour.tourSlug, initialSceneId);
  const [sceneId, setSceneId] = useState(
    validInitialScene?.sceneId ?? tour.scenes[0]?.sceneId ?? "",
  );
  const [drawerOpen, setDrawerOpen] = useState(initialChatOpen);
  const [chatId, setChatId] = useState<string | null>(() => {
    if (isValidChatId(initialChatId)) {
      return initialChatId;
    }
    const active = getActiveChatId();
    if (active) {
      return active;
    }
    return initialChatOpen ? createChatId() : null;
  });
  const [chatLinked, setChatLinked] = useState(
    initialChatOpen ||
      isValidChatId(initialChatId) ||
      Boolean(chatId),
  );

  useEffect(() => {
    if (chatId) {
      setActiveChatId(chatId);
    }
  }, [chatId]);

  const scene = getShowroomScene(tour.tourSlug, sceneId);
  const iframeSrc = useMemo(
    () => scene?.url ?? tour.tourUrl,
    [scene?.url, tour.tourUrl],
  );

  useEffect(() => {
    window.history.replaceState(
      null,
      "",
      withLocalePath(
        locale,
        buildTourUrl({
          tour: tour.tourSlug,
          scene: sceneId || undefined,
          chatId: chatLinked && chatId ? chatId : undefined,
          chatOpen: drawerOpen,
        }),
      ),
    );
  }, [
    chatId,
    chatLinked,
    drawerOpen,
    locale,
    sceneId,
    tour.tourSlug,
  ]);

  const handleOpenChat = () => {
    if (!chatId) {
      setChatId(createChatId());
    }
    setChatLinked(true);
    setDrawerOpen(true);
  };

  const handleCloseChat = () => {
    setDrawerOpen(false);
  };

  const handleNewConversation = () => {
    setChatId(createChatId());
    setChatLinked(true);
  };

  const [viewerVersion, setViewerVersion] = useState(0);
  const handleSceneChange = (nextSceneId: string) => {
    // The embedded tour can move independently of the chat scope.
    if (nextSceneId === sceneId) setViewerVersion((version) => version + 1);
    setSceneId(nextSceneId);
  };

  return (
    <Box
      sx={{
        position: "fixed",
        inset: 0,
        overflow: "hidden",
        bgcolor: "#0b0d10",
      }}
    >
      <Box
        key={viewerVersion}
        component="iframe"
        title={t("viewerTitle", { house: tour.label })}
        src={iframeSrc}
        allow="fullscreen; accelerometer; gyroscope; magnetometer; xr-spatial-tracking"
        allowFullScreen
        referrerPolicy="strict-origin-when-cross-origin"
        sx={{
          display: "block",
          width: "100%",
          height: "100%",
          border: 0,
          bgcolor: "#0b0d10",
        }}
      />

      <Stack
        direction="row"
        spacing={1}
        sx={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          zIndex: 1100,
          p: { xs: 1.25, sm: 2 },
          alignItems: "flex-start",
          justifyContent: "space-between",
          pointerEvents: "none",
          background:
            "linear-gradient(to bottom, rgba(0,0,0,0.46), rgba(0,0,0,0))",
        }}
      >
        <LinkButton
          href="/"
          color="inherit"
          size="small"
          startIcon={<ArrowBackRoundedIcon />}
          sx={{
            pointerEvents: "auto",
            color: "#fff",
            bgcolor: "rgba(15,18,22,0.58)",
            backdropFilter: "blur(10px)",
            "&:hover": { bgcolor: "rgba(15,18,22,0.76)" },
          }}
        >
          {t("backHome")}
        </LinkButton>

        <Chip
          label={tour.label}
          size="small"
          sx={{
            pointerEvents: "auto",
            maxWidth: { xs: 180, sm: 360 },
            color: "#fff",
            bgcolor: "rgba(15,18,22,0.58)",
            backdropFilter: "blur(10px)",
            "& .MuiChip-label": { overflow: "hidden", textOverflow: "ellipsis" },
          }}
        />
      </Stack>

      {!drawerOpen && (
        <Button
          variant="contained"
          size="large"
          startIcon={<ChatBubbleOutlineRoundedIcon />}
          onClick={handleOpenChat}
          sx={{
            position: "absolute",
            right: { xs: 16, sm: 24 },
            bottom: "calc(16px + env(safe-area-inset-bottom))",
            zIndex: 1100,
            borderRadius: 99,
            px: 2.5,
            py: 1.25,
            boxShadow: 6,
          }}
        >
          {t("askAssistant")}
        </Button>
      )}

      <Drawer
        anchor="right"
        open={drawerOpen}
        onClose={handleCloseChat}
        ModalProps={{ keepMounted: true }}
        slotProps={{
          paper: {
            sx: {
              width: { xs: "100%", sm: 440 },
              maxWidth: "100vw",
              height: "100dvh",
              bgcolor: "background.paper",
              overflow: "hidden",
            },
          },
          backdrop: {
            sx: { backgroundColor: "rgba(7, 10, 14, 0.22)" },
          },
        }}
      >
        <Box
          sx={{
            display: "flex",
            flexDirection: "column",
            height: "100%",
            minHeight: 0,
            pt: "env(safe-area-inset-top)",
          }}
        >
          {chatId ? (
            <SceneNavigation.Provider value={{ sceneId, switchTo: handleSceneChange }}>
              <ChatConversation
                key={chatId}
                chatId={chatId}
                locale={locale}
                location={{
                  surface: "tour",
                  tour: tour.tourSlug,
                  ...(sceneId ? { scene: sceneId } : {}),
                }}
                sceneLabel={scene?.label}
                onNewConversation={handleNewConversation}
                onClose={handleCloseChat}
                contextHeader={({ isBusy }) => (
                  <Box
                    sx={{
                      flexShrink: 0,
                      borderBottom: 1,
                      borderColor: "divider",
                      px: 2,
                      py: 1.25,
                      bgcolor: "action.hover",
                    }}
                  >
                    <Stack
                      direction="row"
                      spacing={1}
                      sx={{ alignItems: "center" }}
                    >
                      <Typography
                        variant="caption"
                        color="text.secondary"
                        sx={{ flexShrink: 0, fontWeight: 600 }}
                      >
                        {t("askingAbout")}
                      </Typography>
                      <TextField
                        select
                        size="small"
                        fullWidth
                        value={sceneId}
                        disabled={isBusy}
                        onChange={(event) =>
                          handleSceneChange(event.target.value)
                        }
                        slotProps={{
                          select: { native: true },
                          htmlInput: { "aria-label": t("sceneLabel") },
                        }}
                      >
                        <option value="">{t("wholeShowroom")}</option>
                        {tour.scenes.map((item) => (
                          <option key={item.sceneId} value={item.sceneId}>
                            {item.label}
                          </option>
                        ))}
                      </TextField>
                    </Stack>
                    <Typography
                      variant="caption"
                      color="text.secondary"
                      sx={{ display: "block", mt: 0.75, lineHeight: 1.45 }}
                    >
                      {t("sceneNote")}
                    </Typography>
                  </Box>
                )}
              />
            </SceneNavigation.Provider>
          ) : (
            <Typography
              variant="body2"
              color="text.secondary"
              sx={{ p: 3 }}
              role="status"
            >
              {t("loadingChat")}
            </Typography>
          )}
        </Box>
      </Drawer>
    </Box>
  );
}
